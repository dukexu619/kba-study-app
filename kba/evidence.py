"""M1 - Evidence ingestion.

Turns the three evidence channels into a stream of `Evidence` records for the UKM:
  * self-declared profile  -> weak priors over the concepts named / implied
  * historical corpus       -> stronger evidence from concepts correctly used
  * online interaction       -> live signals (follow-up question = negative, etc.)

For the pilot we drive priors from the persona's declared text plus a coarse
tier-based prior; the online channel is exercised during the agent loop when the
simulated user asks follow-ups. The LLM (M1 Concept Linker / Polarity Classifier)
is used through the `intent="polarity"` path; with the mock backend it is a
deterministic heuristic, so the pipeline runs offline.
"""
from __future__ import annotations

from typing import Dict, List

from .concept_space import ConceptSpace
from .llm import LLMClient
from .ukm import Evidence, UKM

# a weak tier prior: what a "generic" user is assumed to half-know before evidence
TIER_PRIOR = {"intro": 0.55, "intermediate": 0.35, "advanced": 0.2}


def seed_prior_from_profile(
    ukm: UKM, cs: ConceptSpace, declared_text: str, strength: float = 0.6
) -> None:
    """Weak prior: bump concepts whose name appears in the declared text as positive,
    everything else toward its tier prior. Keeps the prior deliberately soft."""
    low = declared_text.lower()
    for cid, c in cs.concepts.items():
        named = c.name.lower() in low or cid.replace("_", " ") in low
        tier_p = TIER_PRIOR.get(c.tier, 0.3)
        # encode tier prior as a soft pseudo-observation
        ukm.update(Evidence(cid, +1 if tier_p >= 0.5 else -1, strength * abs(tier_p - 0.5) * 2, "declared"))
        if named:
            ukm.update(Evidence(cid, +1, strength, "declared"))


def ingest_online_signal(
    ukm: UKM, cs: ConceptSpace, llm: LLMClient, concept: str, utterance: str, seed: int = 0
) -> Evidence:
    """Classify a live user utterance about `concept` into an evidence record."""
    res = llm.complete_json(
        "agent",
        [{"role": "user", "content": f"Classify familiarity signal for '{concept}': {utterance}"}],
        intent="polarity",
        intent_payload={"text": utterance},
        seed=seed,
    )
    ev = Evidence(concept, int(res.get("polarity", -1)), float(res.get("strength", 0.5)), "online")
    ukm.update(ev)
    return ev


def seed_ukm_from_corpus(ukm: UKM, persona: Dict, strength: float = 2.5,
                         noise: float = 0.12, seed: int = 0, fraction: float = 1.0) -> None:
    """Simulate M1 ingesting the user's historical corpus: for each concept, emit
    evidence roughly tracking ground-truth mastery m* (with noise). This is what the
    estimator (E1) would recover from real interaction history; the pilot injects it so
    the controller operates on a realistic UKM rather than the declared prior alone.

    NOTE: uses ground-truth m* only as a *stand-in* for corpus signal in the pilot.
    In the full study this evidence comes from the actual (synthetic) corpus, and the
    Oracle condition is the one that reads m* directly."""
    import random, hashlib
    h = int(hashlib.sha256(f"{persona['id']}|{seed}".encode()).hexdigest()[:8], 16)
    rng = random.Random(h)
    items = list(persona["mastery"].items())
    rng.shuffle(items)
    k = int(round(fraction * len(items)))
    for cid, m in items[:k]:
        mm = min(max(m + rng.uniform(-noise, noise), 0.0), 1.0)
        pol = +1 if mm >= 0.5 else -1
        s = strength * (abs(mm - 0.5) * 2) + 0.15
        ukm.update(Evidence(cid, pol, s, "corpus"))
