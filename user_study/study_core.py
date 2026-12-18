"""Core logic of the KBA user study (no UI). The UI in app.py only calls these functions.

Condition A ("standard assistant"): best method + an explanation of every non-introductory
concept it uses (the paper's B3 baseline). Condition K ("KBA"): the paper's estimator and
controller decide ALLOW / SCAFFOLD / SUBSTITUTE / ESCALATE for this participant. Both
conditions show the same explanation texts (copied from the paper's run log), so the only
difference is the gating, the understanding check and the substitution/flag logic.
"""
from __future__ import annotations
import csv, json, os, random, re, subprocess, sys, tempfile, time
from fractions import Fraction
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.dirname(HERE)
if CODE not in sys.path:
    sys.path.insert(0, CODE)

import yaml
from kba.concept_space import ConceptSpace
from kba.scorer import FamiliarityScorer, ScorerWeights
from kba.controller import BoundaryController, ControllerConfig
from kba.ukm import UKM, Evidence
from kba.evidence import seed_prior_from_profile
from kba.check_bank import SNIPPETS, CONFUSABLE, redact
import i18n

DATA_DIR = os.environ.get("KBA_STUDY_DATA", os.path.join(HERE, "data"))


def _setting(name: str):
    """A setting from the environment, or from Streamlit secrets when the app runs on Streamlit Cloud."""
    v = os.environ.get(name)
    if v:
        return v
    try:
        import streamlit as _st
        return _st.secrets.get(name)
    except Exception:
        return None


# ---------------------------------------------------------------- cloud storage (Streamlit Cloud + GitHub)
# On Streamlit Community Cloud the app's own disk is wiped on every restart, so every file the study
# writes is also stored in a private GitHub repository (DATA_REPO, e.g. "duke/kba-study-data").
GH_TOKEN = _setting("GITHUB_TOKEN")
GH_REPO = _setting("DATA_REPO")
GH_API = os.environ.get("GH_API", "https://api.github.com")
CLOUD = bool(GH_TOKEN and GH_REPO)
_SHA: Dict[str, str] = {}


def _gh(method: str, path: str, body=None):
    import urllib.request, urllib.error
    url = f"{GH_API}/repos/{GH_REPO}" if path is None else f"{GH_API}/repos/{GH_REPO}/contents/{path}"
    req = urllib.request.Request(url, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json",
                                          "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "kba-study"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except OSError as e:
        return 0, {"error": str(e)}


def gh_create(path: str, text: str) -> int:
    """Create a file only if it does not exist yet (used to claim participant numbers).
    Returns the HTTP status: 201 created, 422 already exists, anything else is an error."""
    import base64
    code, res = _gh("PUT", path, {"message": f"add {path}", "content": base64.b64encode(text.encode()).decode()})
    if code in (200, 201):
        _SHA[path] = res.get("content", {}).get("sha", "")
        return 201
    return code


def storage_check():
    """Can the app read and write the data repository? Returns (ok, message for the researcher)."""
    if not CLOUD:
        return True, ""
    code, res = _gh("GET", None)              # the repository itself
    if code == 200 and isinstance(res, dict):
        if not res.get("permissions", {}).get("push", True):
            return False, "The token can read but not write the data repository (Contents: Read and write is needed)."
        return True, ""
    hint = {0: "network error", 401: "token is wrong or expired", 403: "token has no write permission (Contents: Read and write)",
            404: "repository not found: check DATA_REPO (owner/name) and that the token includes this repository"}.get(code, "")
    return False, f"Data storage not reachable (HTTP {code}{': ' + hint if hint else ''}). Check DATA_REPO and GITHUB_TOKEN in the app's Secrets."


def gh_write(path: str, text: str, tries: int = 4) -> bool:
    """Create or overwrite a file."""
    import base64
    for _ in range(tries):
        body = {"message": f"update {path}", "content": base64.b64encode(text.encode()).decode()}
        if path not in _SHA:
            code, res = _gh("GET", path)
            if code == 200 and isinstance(res, dict) and res.get("sha"):
                _SHA[path] = res["sha"]
        if path in _SHA:
            body["sha"] = _SHA[path]
        code, res = _gh("PUT", path, body)
        if code in (200, 201):
            _SHA[path] = res.get("content", {}).get("sha", "")
            return True
        _SHA.pop(path, None)          # stale or missing sha: look it up again and retry
        time.sleep(0.5)
    return False


def gh_read(path: str):
    """Text of a file in the data repository, or None."""
    import base64
    code, res = _gh("GET", path)
    if code == 200 and isinstance(res, dict) and res.get("content") is not None:
        _SHA[path] = res.get("sha", "")
        return base64.b64decode(res["content"]).decode("utf-8")
    return None


def gh_list(path: str) -> List[str]:
    code, res = _gh("GET", path)
    return [x["name"] for x in res] if code == 200 and isinstance(res, list) else []


import queue as _queue, threading as _threading
_UPLOADS: "_queue.Queue" = _queue.Queue()


def _uploader():
    while True:
        local, remote = _UPLOADS.get()
        try:
            with open(local, encoding="utf-8") as fh:
                text = fh.read()
            if not gh_write(remote, text):
                print(f"[kba] upload failed: {remote}", flush=True)
        except Exception as e:      # never let the worker die
            print(f"[kba] upload error {remote}: {e}", flush=True)
        finally:
            _UPLOADS.task_done()


if CLOUD:
    _threading.Thread(target=_uploader, daemon=True).start()


def mirror(local_path: str, remote_path: str) -> None:
    """Queue a copy of a local data file to the data repository (in order, in the background)."""
    if CLOUD:
        _UPLOADS.put((local_path, remote_path))


def flush_uploads(timeout: float = 60.0) -> None:
    if not CLOUD:
        return
    end = time.time() + timeout
    while _UPLOADS.unfinished_tasks and time.time() < end:
        time.sleep(0.2)
ITEMS = json.load(open(os.path.join(HERE, "study_items.json"), encoding="utf-8"))
CFG = yaml.safe_load(open(os.path.join(CODE, "configs", "realcheck_code.yaml")))   # same scorer/controller settings as the paper (code and math)
WEIGHTS = ScorerWeights(CFG["scorer"]["alpha_emb"], CFG["scorer"]["beta_prereq"], CFG["scorer"]["gamma_evid"], CFG["scorer"]["bias"])
CTRL_CFG = ControllerConfig(**CFG["controller"])
WRITEBACK = CFG["writeback"]


def _domain(prefix):
    cs = ConceptSpace.load(os.path.join(CODE, "data", f"{prefix}_concepts.json"), os.path.join(CODE, "data", f"{prefix}_prereq_edges.json"))
    sc = FamiliarityScorer(cs, WEIGHTS)
    return {"cs": cs, "scorer": sc, "controller": BoundaryController(cs, sc, CTRL_CFG)}


DOM = {"code": _domain("code"), "math": _domain("math")}


def _register_zh(items):
    """Version 4 keeps the Chinese texts of new content in study_items.json; put them where the UI looks for them."""
    Q = i18n.QUESTION_ZH
    for t in items.get("tasks", {}).values():
        for p in t["paths"].values():
            for q in p.get("questions", []):
                if q.get("question_zh"):
                    Q[q["question"]] = q["question_zh"]
            mc = p.get("mc") or {}
            if mc.get("question_zh"):
                Q[mc["question"]] = mc["question_zh"]
                for o in mc["options"]:
                    Q[o["text"]] = o.get("text_zh", o["text"])
    for tid, t in items.get("tasks", {}).items():
        if t.get("prompt_zh"):
            i18n.TASK_PROMPT_ZH[tid] = t["prompt_zh"]
    for w in items.get("warmup", []) + items.get("retest", []):
        if w.get("question_zh"):
            Q[w["question"]] = w["question_zh"]
    for cid, pr in items.get("primers", {}).items():
        if pr.get("text_zh"):
            i18n.PRIMER_ZH[cid] = pr["text_zh"]
        if pr.get("example_zh"):
            i18n.EXAMPLE_ZH[cid] = pr["example_zh"]
        if pr.get("steps_zh"):
            i18n.STEPS_ZH[cid] = pr["steps_zh"]
        if pr.get("steps_extra_zh") and cid in i18n.STEPS_ZH and pr["steps_extra_zh"] not in i18n.STEPS_ZH[cid]:
            i18n.STEPS_ZH[cid] = list(i18n.STEPS_ZH[cid]) + [pr["steps_extra_zh"]]
        chk = pr.get("check") or {}
        if chk.get("question_zh"):
            Q[chk["question"]] = chk["question_zh"]
    for cid, (en, zh) in items.get("concept_names", {}).items():
        i18n.CONCEPT_ZH[cid] = zh


_register_zh(ITEMS)
NAME_EN = {cid: en for cid, (en, zh) in ITEMS.get("concept_names", {}).items()}
CS = DOM["code"]["cs"]          # kept for backwards compatibility

# background self-ratings: (label shown, key, domain). Some keys stand for a group of concepts (GROUPS).
SELF_RATED = [("Python basics (variables, if/else, for loops, lists)", "basics", "code"),
              ("Python list comprehensions, e.g. [x for x in a if x > 0]", "comprehension", "code"),
              ("Python dictionaries and sets (dict, set)", "dict_set", "code"),
              ("Recursion and dynamic programming (e.g. counting the ways to climb stairs)", "dp", "code"),
              ("School algebra (solving equations, rewriting expressions such as completing the square)", "math_algebra", "math"),
              ("Counting and combinations ('n choose k')", "math_counting", "math"),
              ("Sums of sequences (arithmetic and geometric series)", "math_series", "math"),
              ("Derivatives and calculus", "math_calculus", "math"),
              ("University math beyond calculus (linear algebra, real or complex analysis, generating functions)", "math_more", "math")]
GROUPS = {"basics": ["variables", "conditionals", "iteration", "list_basics"],
          "dp": ["recursion", "memoization", "dynamic_programming"],
          "dict_set": ["dict", "hashing"],
          "math_algebra": ["arithmetic", "basic_algebra", "fractions", "algebraic_manipulation"],
          "math_calculus": ["calculus_integration"],
          "math_more": ["linear_algebra_eigen", "real_analysis", "complex_analysis", "generating_functions", "bernoulli_numbers"],
          "math_basics": ["arithmetic", "basic_algebra", "fractions"],
          "math_counting": ["counting", "combinatorics"],
          "math_series": ["sequences_series", "geometric_series"],
          "math_advanced": ["complex_analysis", "generating_functions", "calculus_integration", "bernoulli_numbers",
                            "real_analysis", "linear_algebra_eigen"]}
WARMUP_STRENGTH = 2.65     # = the paper's strongest corpus observation (2.5 x 1 + 0.15): one targeted item answered right or wrong
SELF_STRENGTH = 0.6        # same scale as the paper's declared-profile prior


def domain_of_task(tid: str) -> str:
    return ITEMS["tasks"][tid]["domain"]


def concept_name(cid: str, domain: str = None, lang: str = "en") -> str:
    if lang == "zh" and cid in i18n.CONCEPT_ZH:
        return i18n.CONCEPT_ZH[cid]
    if lang != "zh" and cid in NAME_EN:
        return NAME_EN[cid]
    for d in ([domain] if domain else ["code", "math"]):
        if cid in DOM[d]["cs"].concepts:
            return DOM[d]["cs"].concepts[cid].name
    return cid


# ------------------------------------------------------------------ assignment
def assignment(pnum: int) -> Dict:
    """Version 4: 8 cells, cycled by participant number: which assistant comes first x which easy twin goes with the
    first assistant x which hard twin goes with it (the same choice for programming and math). Each block holds, in
    order, an easy programming task, an easy math task, a hard programming task and a hard math task. The hard
    programming tasks are those of the novice tier; experienced participants are switched to the dp tier after the
    background questions (expert_queue)."""
    if "design" not in ITEMS:
        return _assignment_v3(pnum)
    c = (pnum - 1) % 8
    order = ["A", "K"] if c % 2 == 0 else ["K", "A"]
    flip_easy, flip_hard = (c // 2) % 2, (c // 4) % 2
    D = ITEMS["design"]
    tasks = [[], []]
    for level, flip in (("easy", flip_easy), ("hard", flip_hard)):
        for dom in ("code", "math"):
            a, b = D[level][dom]
            tasks[0].append(b if flip else a)
            tasks[1].append(a if flip else b)
    blocks = [{"condition": order[0], "tasks": tasks[0]}, {"condition": order[1], "tasks": tasks[1]}]
    names = {order[0]: "Assistant 1", order[1]: "Assistant 2"}
    return {"pnum": pnum, "cell": c, "blocks": blocks, "names": names}


def _assignment_v3(pnum: int) -> Dict:
    order = ["A", "K"] if pnum % 2 == 1 else ["K", "A"]
    pairs = ITEMS["pairs"] if (pnum // 2) % 2 == 0 else ITEMS["pairs"][::-1]
    blocks = [{"condition": order[0], "tasks": pairs[0]}, {"condition": order[1], "tasks": pairs[1]}]
    names = {order[0]: "Assistant 1", order[1]: "Assistant 2"}
    return {"pnum": pnum, "blocks": blocks, "names": names}


# ------------------------------------------------------------------ grading
def _tokens(s: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9_\-\.]+", str(s).replace("'", "").replace('"', ""))


def _number(s: str):
    s = str(s).strip().replace(" ", "").replace(",", ".")
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        return None


NONE_WORDS = {"none", "null", "无", "空", "没有", "不返回", "没有返回值"}


def grade(answer: str, key: str) -> bool:
    if str(key).strip() == "None":
        return str(answer).strip().lower() in NONE_WORDS
    a_num, k_num = _number(answer), _number(key)
    if k_num is not None and a_num is not None:
        return abs(float(a_num) - float(k_num)) < 1e-6
    a = _tokens(answer)
    return bool(a) and [t.lower() for t in a] == [t.lower() for t in _tokens(key)]


# ------------------------------------------------------------------ user model
def _targets(key: str, domain: str) -> List[str]:
    cids = GROUPS.get(key, [key])
    return [c for c in cids if c in DOM[domain]["cs"].concepts]


EXPERT_YEARS = ("1-3 years", "more than 3 years") if ITEMS.get("version", 1) >= 4 else ("more than 3 years",)


def is_expert(years: str) -> bool:
    """Version 4: participants with 1 year of Python or more get the dynamic-programming tier of hard tasks
    (version 3: more than 3 years, one hard task)."""
    return years in EXPERT_YEARS


def tier_of(years: str) -> str:
    return "dp" if is_expert(years) else "novice"


def warmup_items(expert: bool) -> List[Dict]:
    tier = "dp" if expert else "novice"
    return [w for w in ITEMS["warmup"] if (w.get("tier") or tier) == tier and (expert or not w.get("expert"))]


def expert_queue(queue):
    """Swap the easier task for the harder one (ITEMS['expert_swap']), keeping the block and assistant."""
    swap = ITEMS.get("expert_swap", {})
    return [(b, c, swap.get(t, t)) for b, c, t in queue]


YEARS_ORDER = ["I have never programmed", "less than 6 months", "6-12 months", "1-3 years", "more than 3 years"]
YEARS_TIERS = {"6-12 months": ["intro"], "1-3 years": ["intro", "intermediate"],
               "more than 3 years": ["intro", "intermediate", "advanced"]}


MATH_LEVELS = ["secondary school only", "some university math (e.g. a calculus course)",
               "a math-heavy degree (e.g. math, physics, engineering)"]
MATH_TIERS = {MATH_LEVELS[0]: (["intro"], []), MATH_LEVELS[1]: (["intro", "intermediate"], ["calculus_integration"]),
              MATH_LEVELS[2]: (["intro", "intermediate", "advanced"], [])}


def structured_profile(years: str, ratings: Dict[str, int], math_level: str = "") -> str:
    """Version 4 (anonymous, no free text): the declared profile that the paper's profile prior reads is written from
    the structured answers instead. It names the programming concepts of the tiers that the years of Python imply,
    the math concepts that the level of math studied implies, and the concepts of every self-rated group rated 4 or 5."""
    names = []
    tiers = YEARS_TIERS.get(years, [])
    for cid, c in DOM["code"]["cs"].concepts.items():
        if c.tier in tiers:
            names.append(cid.replace("_", " "))
    mt, extra = MATH_TIERS.get(math_level, ([], []))
    for cid, c in DOM["math"]["cs"].concepts.items():
        if c.tier in mt or cid in extra:
            names.append(cid.replace("_", " "))
    dom_of = {key: d for _, key, d in SELF_RATED}
    for key, r in (ratings or {}).items():
        if key in dom_of and r and r >= 4:
            names += [c.replace("_", " ") for c in _targets(key, dom_of[key])]
    return ", ".join(dict.fromkeys(names))


def build_ukm(profile_text: str, ratings: Dict[str, int], warm_answers: Dict[str, str], expert: bool = False):
    """One UKM per domain from (i) the declared profile (free text up to version 3, structured_profile from
    version 4), (ii) self-ratings 1-5, (iii) the warm-up answers."""
    ukms = {}
    # the profile prior matches concept names in the text; add the English name of any Chinese term found
    text = profile_text or ""
    extra = [cid.replace("_", " ") for cid, zh in i18n.CONCEPT_ZH.items()
             if any(w and w in text for w in [zh.split("（")[0]] + i18n.TERMS_ZH.get(cid, []))]
    text = text + " " + " ".join(extra)
    for d in DOM:
        u = UKM(); seed_prior_from_profile(u, DOM[d]["cs"], text); ukms[d] = u
    dom_of = {key: d for _, key, d in SELF_RATED}
    for key, r in ratings.items():
        if key in dom_of and r and r != 3:
            d = dom_of[key]
            for c in _targets(key, d):
                ukms[d].update(Evidence(c, +1 if r > 3 else -1, SELF_STRENGTH * abs(r - 3) / 2, "self_rating"))
    used = []
    for w in warmup_items(expert):
        ok = grade(warm_answers.get(w["id"], ""), w["answer"])
        for c in _targets(w["concept"], w["domain"]):
            ukms[w["domain"]].update(Evidence(c, +1 if ok else -1, WARMUP_STRENGTH, "warmup"))
        used.append({"id": w["id"], "concept": w["concept"], "correct": ok})
    return ukms, used


def snapshot(ukms) -> Dict:
    return {d: u.snapshot() for d, u in ukms.items()}


def f_values(ukm: UKM, cids, domain: str) -> Dict[str, float]:
    return {c: round(DOM[domain]["scorer"].score(c, ukm), 4) for c in cids}


# ------------------------------------------------------------------ delivery
def _task_for_controller(tid: str) -> Dict:
    t = ITEMS["tasks"][tid]
    return {"id": tid, "prompt": t["prompt"], "ownership": t.get("ownership", []),
            "paths": [{"id": pid, "quality": p["quality"], "footprint": p["footprint"], "solution": p["solution"]}
                      for pid, p in t["paths"].items()]}


def best_path(tid: str) -> str:
    paths = ITEMS["tasks"][tid]["paths"]
    return max(paths, key=lambda pid: paths[pid]["quality"])


def _tier(cid, d):
    return DOM[d]["cs"].concepts[cid].tier


def plan_delivery(condition: str, tid: str, ukms) -> Dict:
    """What the assistant shows for this task. Returns a JSON-serialisable plan."""
    t = ITEMS["tasks"][tid]; d = t["domain"]; ukm = ukms[d]; sc = DOM[d]["scorer"]
    if condition == "A":
        pid = best_path(tid)
        return {"condition": "A", "domain": d, "action": "EXPLAIN", "path": pid, "explain": library(tid, pid), "scaffold": [],
                "flag": [], "alt_path": None, "f": {pid: f_values(ukm, t["paths"][pid]["footprint"], d)}}
    v = DOM[d]["controller"].decide(_task_for_controller(tid), ukm)
    plan = {"condition": "K", "domain": d, "action": v.action, "path": v.chosen_path_id, "explain": [],
            "scaffold": [c for c in (v.scaffold_concepts or []) if c in ITEMS["primers"]
                         # version 4: teach the concepts the solution itself uses; their missing prerequisites stay
                         # available under "review the more basic ideas" (review_concepts), so a fence problem does
                         # not open with geometric series just because the concept graph lists it before calculus
                         and (ITEMS.get("version", 1) < 4 or c in t["paths"][v.chosen_path_id]["footprint"])],
            "scaffold_controller": list(v.scaffold_concepts or []),
            "flag": [], "alt_path": None,
            "f": {pid: f_values(ukm, p["footprint"], d) for pid, p in t["paths"].items()},
            "rationale": {k: v.rationale.get(k) for k in ("why", "hops", "preferred_path") if k in v.rationale}}
    if v.action == "ESCALATE":
        fp = t["paths"][v.chosen_path_id]["footprint"]
        plan["flag"] = [c for c in fp if sc.score(c, ukm) < CTRL_CFG.tau_high]

        def min_f(pid):           # offer a simpler version only if another method is closer to the boundary
            return min(sc.score(c, ukm) for c in t["paths"][pid]["footprint"])
        others = [pid for pid in t["paths"] if pid != v.chosen_path_id and min_f(pid) > min_f(v.chosen_path_id)]
        plan["alt_path"] = max(others, key=min_f) if others else None
    if v.action == "SUBSTITUTE":
        plan["alt_path"] = best_path(tid)     # the more advanced method, mentioned to the participant
    plan["explain"] = library(tid, plan["path"])
    return plan


def library(tid: str, pid: str) -> List[str]:
    """Version 4: explanations offered under a solution, folded until the participant opens one: every concept the
    solution uses that has an explanation, most basic first. Both assistants offer the same ones for the same solution."""
    t = ITEMS["tasks"][tid]; d = t["domain"]; depth = DOM[d]["cs"]._depths()
    fp = [c for c in t["paths"][pid]["footprint"] if c in ITEMS["primers"]]
    return sorted(fp, key=lambda c: (depth.get(c, 0), fp.index(c)))


RETEST_N = 4


def retest_items(warm_graded: List[Dict], taught: Dict[str, List[str]], shown: Dict[str, List[str]]) -> List[Dict]:
    """Version 4: up to RETEST_N items at the end, parallel to warm-up items the participant did not get right, for
    concepts that came up in the tasks. Concepts taught by KBA and concepts only offered (folded) by the standard
    assistant are taken in turn, so both kinds are re-tested. taught/shown: {"A": [...], "K": [...]} concepts."""
    bank = {r["concept"]: r for r in ITEMS.get("retest", [])}
    wrong = [w["concept"] for w in warm_graded if not w["correct"]]

    def key_of(cid):                       # warm-up keys can stand for a group of concepts
        for k, members in GROUPS.items():
            if cid in members and k in bank:
                return k
        return cid

    seen_k = [key_of(c) for c in taught.get("K", [])]
    seen_a = [key_of(c) for c in shown.get("A", []) + shown.get("K", [])]
    k_side = [c for c in dict.fromkeys(seen_k) if c in wrong and c in bank]
    a_side = [c for c in dict.fromkeys(seen_a) if c in wrong and c in bank and c not in k_side]
    out = []
    while (k_side or a_side) and len(out) < RETEST_N:
        for side in (k_side, a_side):
            if side and len(out) < RETEST_N:
                out.append(side.pop(0))
    return [bank[c] for c in out]


def primer_text(cid: str, lang: str = "en") -> str:
    return i18n.PRIMER_ZH[cid] if lang == "zh" and cid in i18n.PRIMER_ZH else ITEMS["primers"][cid]["text"]


def _hide_name(text: str, cid: str, d: str, lang: str = "en") -> str:
    if lang == "zh":
        out = text
        for w in sorted(i18n.TERMS_ZH.get(cid, []) + [i18n.CONCEPT_ZH.get(cid, cid).split("（")[0]], key=len, reverse=True):
            out = out.replace(w, "这种方法" if d == "code" else "这个概念")
        return out
    if d == "code":
        return redact(text, cid, CS)
    out = text
    for w in sorted({concept_name(cid, d), cid.replace("_", " ")}, key=len, reverse=True):
        out = re.sub(re.escape(w), "this idea", out, flags=re.I)
    return out


def make_check(cid: str, pnum: int, d: str = "code", lang: str = "en") -> Dict:
    """Understanding check after a scaffold. Version 2: a programming concept with its own check question
    (written for this study, see build_items.py) uses that question."""
    own = ITEMS["primers"].get(cid, {}).get("check")
    if own:
        return {"concept": cid, "kind": "question", "question": own["question"], "options": own["options"],
                "correct": own["answer"], "code": own.get("code")}
    return _make_check_v1(cid, pnum, d, lang)


def _make_check_v1(cid: str, pnum: int, d: str = "code", lang: str = "en") -> Dict:
    """Understanding check after a scaffold (version 1).
    Programming: the paper's application check (name-hidden explanation -> pick the snippet that uses it).
    Math: name-hidden explanation -> pick the idea's name (there is no snippet bank for math)."""
    rng = random.Random(f"app-{cid}-{pnum}")
    text = _hide_name(primer_text(cid, lang), cid, d, lang)
    if d == "code" and cid in SNIPPETS:
        pool = [o for o in SNIPPETS if o != cid and o in CS.concepts and o not in CONFUSABLE.get(cid, [])]
        ids = [cid] + rng.sample(pool, 2); rng.shuffle(ids)
        return {"concept": cid, "kind": "snippet", "primer_redacted": text,
                "options": [{"label": "ABC"[i], "code": SNIPPETS[c], "concept": c} for i, c in enumerate(ids)],
                "correct": "ABC"[ids.index(cid)]}
    pool = [o for o in DOM[d]["cs"].concepts if o != cid and _tier(o, d) != "intro"]
    ids = [cid] + rng.sample(pool, 2); rng.shuffle(ids)
    return {"concept": cid, "kind": "name", "primer_redacted": text,
            "options": [{"label": "ABC"[i], "text": concept_name(c, d, lang), "concept": c} for i, c in enumerate(ids)],
            "correct": "ABC"[ids.index(cid)]}


def teach_chain(tid: str, pid: str, ukms) -> List[str]:
    """Used when the participant answers an ESCALATE by asking to be taught first (the paper's 'teach_me'
    option): every concept of the method that is not yet in the boundary, preceded by its missing
    prerequisites, most basic first, limited to concepts that have an explanation."""
    t = ITEMS["tasks"][tid]; d = t["domain"]; ukm = ukms[d]; cs = DOM[d]["cs"]; sc = DOM[d]["scorer"]
    known = ukm.known_set(CTRL_CFG.tau_high)
    need = []
    for c in t["paths"][pid]["footprint"]:
        if sc.score(c, ukm) >= CTRL_CFG.tau_high:
            continue
        need += [p for p in cs.all_prereqs(c) if p not in known
                 # version 4: missing prerequisites are taught when they are basic (intro) or used by the solution
                 and (ITEMS.get("version", 1) < 4 or _tier(p, d) == "intro" or p in t["paths"][pid]["footprint"])] + [c]
    depth = cs._depths()
    basic = ["variables", "list_basics", "iteration", "conditionals"]      # teaching order among equally basic ideas
    out = []
    for c in sorted(dict.fromkeys(need), key=lambda c: (depth.get(c, 0), basic.index(c) if c in basic else 9)):
        if c in ITEMS["primers"] and c not in out:
            out.append(c)
    return out


def review_concepts(cid: str, d: str, skip) -> List[str]:
    """More basic ideas that cid builds on and that have an explanation (offered for optional review)."""
    cs = DOM[d]["cs"]; depth = cs._depths()
    return sorted((p for p in cs.all_prereqs(cid) if p in ITEMS["primers"] and p not in skip), key=lambda c: depth.get(c, 0))


def write_back(ukms, d: str, cid: str) -> None:
    ukms[d].write_back(cid, WRITEBACK["mastery_on_scaffold"], WRITEBACK["uncertainty_on_scaffold"])


# ------------------------------------------------------------------ modification task
# Participant code runs on the researcher's computer, so it is checked and run in a restricted way:
#  1. a syntax check that allows only plain Python (no import, no file access, no dunder tricks);
#  2. execution in a separate process with a small whitelist of built-in functions and a time limit.
BLOCKED_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "getattr",
                 "setattr", "delattr", "input", "breakpoint", "help", "exit", "quit", "memoryview", "type",
                 "object", "super", "classmethod", "staticmethod", "property", "dir", "id"}
SAFE_BUILTINS = ["abs", "all", "any", "bool", "chr", "dict", "divmod", "enumerate", "filter", "float",
                 "frozenset", "hash", "int", "isinstance", "iter", "len", "list", "map", "max", "min", "next",
                 "ord", "pow", "print", "range", "reversed", "round", "set", "slice", "sorted", "str", "sum",
                 "tuple", "zip", "AssertionError", "Exception", "IndexError", "KeyError", "StopIteration",
                 "TypeError", "ValueError", "ZeroDivisionError", "RecursionError"]
RUNNER = r"""
import builtins, json, sys
sys.setrecursionlimit(3000)
job = json.loads(sys.stdin.read())
safe = {k: getattr(builtins, k) for k in job["builtins"]}
env = {"__builtins__": safe, "__name__": "__participant__"}
exec(compile(job["code"], "<participant>", "exec"), env)
exec(compile(job["test"], "<test>", "exec"), env)
"""


def check_code(code: str):
    """Return None if the code may be run, else a short reason."""
    import ast
    if code is None or len(code) > 4000:
        return "too long"
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"syntax error: {e.msg}"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return "import is not allowed"
        if isinstance(node, (ast.Global, ast.Nonlocal, ast.AsyncFunctionDef, ast.Await, ast.ClassDef)):
            return f"{type(node).__name__} is not allowed"
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return "attributes starting with _ are not allowed"
        if isinstance(node, ast.Name) and (node.id in BLOCKED_NAMES or node.id.startswith("__")):
            return f"'{node.id}' is not allowed"
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and "__" in node.value:
            return "strings containing __ are not allowed"
    return None


def run_tests(code: str, tests: str, timeout: float = 5.0) -> Dict:
    lines = [l for l in tests.splitlines() if l.strip()]
    why = check_code(code)
    if why:
        return {"passed": 0, "total": len(lines), "rejected": why}
    passed = 0
    for l in lines:
        job = json.dumps({"code": code, "test": l, "builtins": SAFE_BUILTINS})
        try:
            r = subprocess.run([sys.executable, "-I", "-c", RUNNER], input=job, capture_output=True,
                               text=True, timeout=timeout)
            passed += int(r.returncode == 0)
        except subprocess.TimeoutExpired:
            pass
    return {"passed": passed, "total": len(lines)}


# Version 4 first dropped the nickname (anonymous design); it is back by default so the researcher can keep track of
# participants. It is still stored apart from the answers (nicknames/P###.txt). Set COLLECT_NICKNAME = "0" in the
# app's settings or secrets to run without it.
COLLECT_NICKNAME = str(_setting("COLLECT_NICKNAME") or "1") == "1"

# ------------------------------------------------------------------ personal links (remote mode)
REMOTE = str(_setting("KBA_REMOTE") or "") == "1" or CLOUD


def _secret() -> bytes:
    if _setting("LINK_SECRET"):
        return str(_setting("LINK_SECRET")).encode()
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, "link_secret.txt")
    if not os.path.exists(path):
        import secrets
        open(path, "w").write(secrets.token_hex(16))
    return open(path).read().strip().encode()


def link_token(pnum: int, lang: str) -> str:
    import hashlib, hmac
    return hmac.new(_secret(), f"{pnum}|{lang}".encode(), hashlib.sha256).hexdigest()[:10]


def check_link(p: str, lang: str, k: str):
    """Return the participant number if the link is genuine, else None."""
    import hmac
    if not (p and p.isdigit() and lang in ("en", "zh") and k):
        return None
    return int(p) if hmac.compare_digest(link_token(int(p), lang), k) else None


# ------------------------------------------------------------------ resume after a reload (version 2)
def ukm_dump(ukms) -> Dict:
    return {d: {c: [round(b.a, 6), round(b.b, 6)] for c, b in u.beliefs.items()} for d, u in ukms.items()}


def ukm_load(data: Dict):
    from kba.ukm import Belief
    return {d: UKM(beliefs={c: Belief(a, b) for c, (a, b) in beliefs.items()}) for d, beliefs in data.items()}


def save_state(pnum: int, state: Dict) -> None:
    """Where the participant is, so that reloading the page (or coming back) continues the same session."""
    folder = os.path.join(DATA_DIR, "state"); os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"P{pnum:03d}.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False)
    os.replace(tmp, path)
    mirror(path, f"state/P{pnum:03d}.json")


def load_state(pnum: int):
    path = os.path.join(DATA_DIR, "state", f"P{pnum:03d}.json")
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except ValueError:
            pass
    if CLOUD:
        txt = gh_read(f"state/P{pnum:03d}.json")
        if txt:
            try:
                return json.loads(txt)
            except ValueError:
                return None
    return None


def _nick_key(nickname: str) -> str:
    import hashlib
    return hashlib.sha256(nickname.strip().lower().encode()).hexdigest()[:16]


def resume_lookup(nickname: str):
    """The most recent session started under this nickname, if any: {pnum, lang, t, finished}."""
    key = _nick_key(nickname)
    path = os.path.join(DATA_DIR, "resume", f"{key}.json")
    txt = open(path, encoding="utf-8").read() if os.path.exists(path) else (gh_read(f"resume/{key}.json") if CLOUD else None)
    try:
        return json.loads(txt) if txt else None
    except ValueError:
        return None


def resume_save(nickname: str, pnum: int, lang: str, finished: bool = False) -> None:
    key = _nick_key(nickname)
    folder = os.path.join(DATA_DIR, "resume"); os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{key}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"pnum": pnum, "lang": lang, "t": round(time.time()), "finished": finished}, fh)
    mirror(path, f"resume/{key}.json")


# ------------------------------------------------------------------ logging
def log_path(pnum: int) -> str:
    os.makedirs(DATA_DIR, exist_ok=True)
    return os.path.join(DATA_DIR, f"P{pnum:03d}.jsonl")


def used_ids() -> set:
    """Every participant number ever started: the registry file plus any data file present.
    The registry is append-only, so a number stays used even if its data file is moved away."""
    os.makedirs(DATA_DIR, exist_ok=True)
    ids = set()
    reg = os.path.join(DATA_DIR, "used_ids.txt")
    if os.path.exists(reg):
        ids |= {int(x) for x in open(reg, encoding="utf-8").read().split() if x.strip().isdigit()}
    for f in os.listdir(DATA_DIR):
        m = re.fullmatch(r"P(\d+)\.jsonl", f)
        if m:
            ids.add(int(m.group(1)))
    claim_dir = os.path.join(DATA_DIR, "ids")
    if os.path.isdir(claim_dir):
        ids |= {int(f) for f in os.listdir(claim_dir) if f.isdigit()}
    if CLOUD:
        ids |= {int(f) for f in gh_list("ids") if f.isdigit()}
    return ids


def allocate_id(start: int = 1, stop: int = 900) -> int:
    """Give the next free participant number, safely even if two people start at the same moment:
    each number is claimed by creating data/ids/<n> exclusively, so only one session can get it."""
    claim_dir = os.path.join(DATA_DIR, "ids")
    os.makedirs(claim_dir, exist_ok=True)
    used = used_ids()
    for n in range(start, stop):
        if n in used:
            continue
        if CLOUD:                      # the data repository decides: only one session can create ids/<n>
            code = gh_create(f"ids/{n}", time.strftime("%Y-%m-%d %H:%M:%S"))
            if code == 201:
                register_id(n)
                return n
            if code == 422:            # someone else already has this number
                continue
            raise RuntimeError(f"data storage error (HTTP {code}) while claiming a participant number")
        try:
            fd = os.open(os.path.join(claim_dir, str(n)), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
        except FileExistsError:
            continue
        register_id(n)
        return n
    raise RuntimeError("no free participant number left")


def access_code() -> str:
    """Short code the researcher gives participants together with the study address."""
    if _setting("ACCESS_CODE"):
        return str(_setting("ACCESS_CODE")).strip().upper()
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, "access_code.txt")
    if not os.path.exists(path):
        import secrets
        alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
        open(path, "w").write("".join(secrets.choice(alphabet) for _ in range(6)))
    return open(path).read().strip()


def save_nickname(pnum: int, nickname: str) -> None:
    """Nicknames are kept apart from the study data, only so the researcher can reach / pay people."""
    path = os.path.join(DATA_DIR, "nicknames.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["participant", "nickname", "time"])
        w.writerow([pnum, nickname, time.strftime("%Y-%m-%d %H:%M")])
    if CLOUD:
        gh_write(f"nicknames/P{pnum:03d}.txt", f"{pnum},{nickname},{time.strftime('%Y-%m-%d %H:%M')}\n")


def register_id(pnum: int) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "used_ids.txt"), "a", encoding="utf-8") as fh:
        fh.write(f"{pnum}\n")
    if CLOUD and str(pnum) not in gh_list("ids"):
        gh_create(f"ids/{pnum}", time.strftime("%Y-%m-%d %H:%M:%S"))


def next_free(start: int = 1, stop: int = 900) -> int:
    used = used_ids()
    return next((n for n in range(start, stop) if n not in used), stop)


def _seed_from_cloud(local_path: str, remote_path: str) -> None:
    """Streamlit Cloud forgets its disk when the app restarts. Before appending to a participant's file that is
    missing here, fetch the copy already in the data repository, so the upload does not replace it with only
    the new lines (this lost earlier rows on 2026-12-16)."""
    if CLOUD and not os.path.exists(local_path):
        txt = gh_read(remote_path)
        if txt:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(txt if txt.endswith("\n") else txt + "\n")


def log(pnum: int, event: str, **payload) -> None:
    rec = {"t": round(time.time(), 3), "event": event, **payload}
    _seed_from_cloud(log_path(pnum), f"P{pnum:03d}.jsonl")
    with open(log_path(pnum), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    mirror(log_path(pnum), f"P{pnum:03d}.jsonl")


TASK_FIELDS = ["version", "pnum", "lang", "block", "condition", "assistant", "domain", "task", "action", "path", "best_path",
               "n_scaffold", "check_pass", "escalate_choice", "self_rating", "q1_correct", "q2_correct", "mc_correct",
               "q_score", "t_assistant_s", "t_tests_s", "away_n", "away_s", "via_link",
               "difficulty", "tier", "n_offered", "n_opened", "opened", "t_open_s"]
VERSION = ITEMS.get("version", 1)


def save_task_row(row: Dict) -> None:
    path = os.path.join(DATA_DIR, "tasks.csv")
    if os.path.exists(path):        # an older file with different columns is set aside, not mixed in
        with open(path, encoding="utf-8") as fh:
            header = fh.readline().strip().split(",")
        if header != TASK_FIELDS:
            os.replace(path, os.path.join(DATA_DIR, f"tasks_oldformat_{int(time.time())}.csv"))
    new = not os.path.exists(path)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=TASK_FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)
    # one small table per participant as well, so separate sessions never write to the same file
    per = os.path.join(DATA_DIR, "tasks")
    os.makedirs(per, exist_ok=True)
    pfile = os.path.join(per, f"P{int(row['pnum']):03d}.csv")
    _seed_from_cloud(pfile, f"tasks/P{int(row['pnum']):03d}.csv")
    pnew = not os.path.exists(pfile)
    with open(pfile, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=TASK_FIELDS, extrasaction="ignore")
        if pnew:
            w.writeheader()
        w.writerow(row)
    mirror(pfile, f"tasks/P{int(row['pnum']):03d}.csv")
