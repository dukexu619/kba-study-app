"""Pluggable LLM client.

Two backends:
  * MockBackend    -- deterministic, offline; lets the whole harness run without a GPU.
                      It is intentionally *shallow*: it fabricates structurally-valid
                      outputs so the plumbing (parsing, metrics, logging) can be tested.
                      Numbers produced under the mock backend are NOT results.
  * OpenAIBackend  -- any OpenAI-compatible endpoint (vLLM `--api-server`, etc.).

Every call goes through `LLMClient.complete(role, messages, **kw)` where `role` is one of
{"agent", "user", "judge"} so the three logical models can be different checkpoints
(anti-collusion between agent and simulated user; see SUP §A4).

The mock backend is driven by lightweight `intent` hints passed by callers so that a
caller can get a usable structured answer offline. Real backends ignore `intent`.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _stable_rng(*parts: Any) -> float:
    """Deterministic float in [0,1) from arbitrary parts (for reproducible mock)."""
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


@dataclass
class LLMConfig:
    backend: str = "mock"
    base_url: str = "http://localhost:8000/v1"
    user_base_url: str = ""      # falls back to base_url if empty
    judge_base_url: str = ""     # falls back to base_url if empty
    api_key: str = "EMPTY"
    agent_model: str = "mock-agent"
    user_model: str = "mock-user"
    judge_model: str = "mock-judge"
    temperature_agent: float = 0.7
    temperature_user: float = 0.7
    temperature_judge: float = 0.0
    max_tokens: int = 1024

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "LLMConfig":
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore
        return cls(**{k: v for k, v in d.items() if k in known})


@dataclass
class LLMClient:
    cfg: LLMConfig
    call_log: List[Dict[str, Any]] = field(default_factory=list)
    _openai: Dict[str, Any] = field(default_factory=dict)

    def _base_url(self, role: str) -> str:
        if role == 'user' and self.cfg.user_base_url:
            return self.cfg.user_base_url
        if role == 'judge' and self.cfg.judge_base_url:
            return self.cfg.judge_base_url
        return self.cfg.base_url

    def _model_and_temp(self, role: str):
        if role == "agent":
            return self.cfg.agent_model, self.cfg.temperature_agent
        if role == "user":
            return self.cfg.user_model, self.cfg.temperature_user
        if role == "judge":
            return self.cfg.judge_model, self.cfg.temperature_judge
        raise ValueError(f"unknown role {role!r}")

    # ---- public API -------------------------------------------------------
    def complete(
        self,
        role: str,
        messages: List[Dict[str, str]],
        *,
        intent: Optional[str] = None,
        intent_payload: Optional[Dict[str, Any]] = None,
        seed: int = 0,
        **kw,
    ) -> str:
        model, temp = self._model_and_temp(role)
        if self.cfg.backend == "mock":
            out = _mock_complete(role, messages, intent, intent_payload or {}, seed)
        elif self.cfg.backend == "openai":
            out = self._openai_complete(role, model, temp, messages, **kw)
        else:
            raise ValueError(f"unknown backend {self.cfg.backend!r}")
        self.call_log.append(
            {"role": role, "model": model, "intent": intent, "chars_out": len(out)}
        )
        return out

    def complete_json(self, role: str, messages, **kw) -> Any:
        """complete() + tolerant JSON extraction; returns {} on failure (never raises)."""
        raw = self.complete(role, messages, **kw)
        try:
            return extract_json(raw)
        except Exception:
            return {}

    def complete_choice(self, role, messages, choices, *, intent=None,
                        intent_payload=None, seed=0, **kw) -> str:
        """Return exactly one of `choices`. Robust: openai uses vLLM guided_choice so the
        model is CONSTRAINED to emit one of the options (no JSON, no parse failures);
        mock returns a mechanism-faithful choice. Falls back to choices[0] on any error."""
        model, temp = self._model_and_temp(role)
        if self.cfg.backend == "mock":
            out = _mock_choice(intent, intent_payload or {}, choices, seed)
        elif self.cfg.backend == "openai":
            try:
                from openai import OpenAI
                burl = self._base_url(role)
                if burl not in self._openai:
                    self._openai[burl] = OpenAI(base_url=burl, api_key=self.cfg.api_key)
                resp = self._openai[burl].chat.completions.create(
                    model=model, messages=messages,
                    temperature=kw.get("temperature", temp),
                    max_tokens=kw.get("max_tokens", 32), seed=kw.get("seed", seed),
                    extra_body={"guided_choice": list(choices)},
                )
                out = (resp.choices[0].message.content or "").strip()
                if out not in choices:  # safety: snap to nearest / first
                    out = next((c for c in choices if c in out), choices[0])
            except Exception:
                out = choices[0]
        else:
            raise ValueError(f"unknown backend {self.cfg.backend!r}")
        self.call_log.append({"role": role, "model": model, "intent": intent, "choice": out})
        return out

    # ---- openai backend ---------------------------------------------------
    def _openai_complete(self, role, model, temp, messages, **kw) -> str:
        from openai import OpenAI  # lazy import
        burl = self._base_url(role)
        if burl not in self._openai:
            self._openai[burl] = OpenAI(base_url=burl, api_key=self.cfg.api_key)
        client = self._openai[burl]
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=kw.get("temperature", temp),
            max_tokens=kw.get("max_tokens", self.cfg.max_tokens),
            seed=kw.get("seed", 0),
        )
        return resp.choices[0].message.content or ""


def extract_json(raw: str) -> Any:
    """Pull the first JSON object/array out of a possibly noisy completion."""
    raw = raw.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", raw, re.DOTALL)
    if fence:
        raw = fence.group(1).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        i, j = raw.find(opener), raw.rfind(closer)
        if 0 <= i < j:
            try:
                return json.loads(raw[i : j + 1])
            except json.JSONDecodeError:
                continue
    return json.loads(raw)  # let it raise if truly unparseable


# ---------------------------------------------------------------------------
# Mock backend: intent-driven, deterministic, structurally valid.
# ---------------------------------------------------------------------------
def _mock_choice(intent, payload, choices, seed) -> str:
    """Mechanism-faithful categorical answer for offline testing. Correct iff the probed
    concept is within the (ground-truth) reach; else a deterministic wrong option."""
    in_reach = payload.get("in_reach", False)
    correct = payload.get("correct", choices[0])
    r = _stable_rng("choice", intent, payload.get("persona"), payload.get("key"), seed)
    p_correct = 0.85 if in_reach else 0.2
    if r < p_correct:
        return correct if correct in choices else choices[0]
    wrong = [c for c in choices if c != correct]
    return wrong[int(r * 1000) % len(wrong)] if wrong else choices[0]


def _mock_complete(role, messages, intent, payload, seed) -> str:
    if intent == "footprint":
        # echo concepts the caller already parsed heuristically
        return json.dumps({"concepts": payload.get("concepts", [])})

    if intent == "polarity":
        # crude sentiment: "what is" -> negative evidence, "I used/know" -> positive
        text = payload.get("text", "").lower()
        pol = -1 if any(w in text for w in ("what is", "don't", "explain", "confused")) else 1
        strength = 0.8 if any(w in text for w in ("i implemented", "i used", "i know")) else 0.5
        return json.dumps({"polarity": pol, "strength": strength})

    if intent == "agent_plan":
        # choose a solution path from the task's lattice
        paths = payload.get("paths", [])
        cond = payload.get("condition", "B0_vanilla")
        # B0/B1/B2 (no controller) pick the highest-quality path regardless of footprint
        idx = 0
        best = -1.0
        for i, p in enumerate(paths):
            q = p.get("quality", 0.5)
            if q > best:
                best, idx = q, i
        return json.dumps({"chosen_path": idx})

    if intent == "scaffold":
        target = payload.get("target", "the concept")
        anchors = payload.get("anchors", [])
        anchor = anchors[0] if anchors else "something you already know"
        return (
            f"Quick primer on {target}: think of it as an extension of {anchor}. "
            f"It lets you handle the same goal with a bit more machinery. "
            f"You do not need the full theory to follow the result."
        )

    if intent == "answer":
        # final answer text; length scales with #steps for realism
        steps = payload.get("steps", [])
        return "Solution:\n" + "\n".join(f"- {s}" for s in steps) + "\nDone."

    if intent == "user_quiz":
        # simulated user answers a multiple-choice quiz.
        # Correct iff the probed concept is within the user's ground-truth mastery,
        # OR it was scaffolded/allowed to the user in this episode.
        mastery = payload.get("mastery", 0.0)
        exposed = payload.get("exposed", False)
        soft = payload.get("soft_help", 0.0)
        p_correct = min(0.95, 0.12 + 0.8 * mastery + (0.35 if exposed else 0.0) + 0.25 * soft)
        r = _stable_rng("quiz", payload.get("concept"), payload.get("persona"), seed)
        choice = payload.get("answer_index", 0) if r < p_correct else (payload.get("answer_index", 0) + 1) % payload.get("n_options", 3)
        return json.dumps({"choice": choice})

    if intent == "user_explain_back":
        # explanation quality tracks how much of the footprint was within reach
        frac = payload.get("comprehensible_fraction", 0.0)
        r = _stable_rng("eb", payload.get("persona"), payload.get("task"), seed)
        soft = payload.get("soft_help", 0.0)
        score = max(0.0, min(1.0, 0.15 + 0.72 * frac + 0.25 * soft + 0.1 * (r - 0.5)))
        return json.dumps({"explanation": "I think the plan ...", "self_score": round(score, 3)})

    if intent == "user_detect_flaw":
        # can the user catch an injected flaw? Needs the relevant concept in reach.
        concept_in_reach = payload.get("flaw_concept_in_reach", False)
        r = _stable_rng("flaw", payload.get("persona"), payload.get("task"), seed)
        soft = payload.get("soft_help", 0.0)
        p = (0.75 if concept_in_reach else 0.12) + 0.15 * soft
        return json.dumps({"detected": bool(r < p)})

    if intent == "judge_explain_back":
        # judge scores an explanation; mock mirrors the user's self_score with noise
        base = payload.get("self_score", 0.5)
        r = _stable_rng("judge_eb", payload.get("persona"), payload.get("task"), seed)
        return json.dumps({"score": round(max(0.0, min(1.0, base + 0.05 * (r - 0.5))), 3)})

    if intent == "judge_task_quality":
        # judge scores task quality of the delivered solution
        q = payload.get("intrinsic_quality", 0.5)
        r = _stable_rng("judge_tq", payload.get("task"), payload.get("condition"), seed)
        return json.dumps({"score": round(max(0.0, min(1.0, q + 0.04 * (r - 0.5))), 3)})

    if intent == "user_localize_bug":
        # objective FDR: user names the bug concept iff it is within reach.
        in_reach = payload.get("bug_concept_in_reach", False)
        soft = payload.get("soft_help", 0.0)
        r = _stable_rng("loc", payload.get("persona"), payload.get("task"), seed)
        p_detect = (0.78 if in_reach else 0.12) + 0.15 * soft
        if r < p_detect:
            return json.dumps({"has_bug": True, "concept": payload.get("bug_concept", "")})
        return json.dumps({"has_bug": False, "concept": ""})

    # default: echo a short deterministic string
    return f"[mock:{role}] " + (intent or "noop")
