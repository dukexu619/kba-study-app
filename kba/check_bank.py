"""Rebuttal additions: stronger understanding checks and label-blind comprehension probes.

Why: reviewers (R2, R3, R5) noted that (a) the controlled-track check is permissive and
(b) the primer text names the concept, so a name-recognition check can be passed by reading.
This module provides, for every code concept:
  * redact(text, cid, cs)      -> primer with the concept's name/stems replaced by "this technique"
  * three understanding checks the simulated user must answer (guided choice, judge-free):
      - visible      : original check  (primer as-is -> pick the technique NAME)
      - redacted_name: redacted primer -> pick the technique NAME        (no label leakage)
      - application  : redacted primer -> pick the CODE SNIPPET that uses the technique (transfer)
  * cqa_probe(..., blind=True) -> CQA with primers unlabeled and redacted.
Snippets are hand-authored (no LLM) and never name the technique in identifiers or comments.
"""
from __future__ import annotations
import random, re
from typing import Dict, List, Optional

LETTERS = ["A", "B", "C", "D", "E"]

# stems to redact (case-insensitive, suffix-tolerant), per concept id
TERMS: Dict[str, List[str]] = {
    "variables": ["variable", "assignment", "assign"],
    "iteration": ["loop", "iterat", "for-loop", "while"],
    "list_basics": ["list", "indexing", "index"],
    "dict": ["dictionar", "dict", "key-value", "key/value"],
    "string_basics": ["string"],
    "conditionals": ["conditional", "if-statement", "if statement", "branch"],
    "nested_loops": ["nested", "inner loop", "outer loop", "double loop"],
    "comprehension": ["comprehension"],
    "hashing": ["hash", "hashmap", "hash map", "hash set", "hash table", "lookup table"],
    "sorting": ["sort"],
    "two_pointers": ["two-pointer", "two pointer", "pointer"],
    "stack": ["stack", "lifo", "last-in", "last in"],
    "recursion": ["recurs", "recursive"],
    "memoization": ["memo", "cache", "caching"],
    "dynamic_programming": ["dynamic programming", "dynamic-programming", "dp", "subproblem", "tabulat"],
    "graph_bfs": ["bfs", "breadth-first", "breadth first", "graph", "queue", "frontier", "level-order"],
    "regex": ["regex", "regular expression", "pattern match", "re module"],
    "bit_manipulation": ["bitwise", "bit manipulation", "xor", "bit shift", "bitmask", "mask", "bits"],
}

# hand-authored snippets: each clearly uses the technique; identifiers never name it
SNIPPETS: Dict[str, str] = {
    "variables": "total = 0\ntotal = total + 5\nlabel = 'done'\nprint(total, label)",
    "iteration": "for x in nums:\n    print(x)",
    "list_basics": "a = [3, 1, 2]\nfirst = a[0]\na.append(9)\nprint(a[-1])",
    "dict": "d = {'a': 1}\nd['b'] = 2\nprint(d['a'])",
    "string_basics": "s = 'hello'\nprint(s.upper(), s[0], len(s))",
    "conditionals": "if x > 0:\n    y = 1\nelse:\n    y = -1",
    "nested_loops": "for i in range(len(a)):\n    for j in range(i + 1, len(a)):\n        if a[i] + a[j] == t:\n            return (i, j)",
    "comprehension": "return [x * x for x in nums if x % 2 == 0]",
    "hashing": "seen = {}\nfor i, x in enumerate(nums):\n    if t - x in seen:\n        return [seen[t - x], i]\n    seen[x] = i",
    "sorting": "a = sorted(nums)\nreturn a[0], a[-1]",
    "two_pointers": "i, j = 0, len(a) - 1\nwhile i < j:\n    s = a[i] + a[j]\n    if s == t:\n        return (i, j)\n    if s < t:\n        i += 1\n    else:\n        j -= 1",
    "stack": "st = []\nfor ch in s:\n    if ch == '(':\n        st.append(ch)\n    elif not st or st.pop() != '(':\n        return False\nreturn not st",
    "recursion": "def f(n):\n    if n <= 1:\n        return n\n    return f(n - 1) + f(n - 2)",
    "memoization": "saved = {}\ndef f(n):\n    if n in saved:\n        return saved[n]\n    r = n if n < 2 else f(n - 1) + f(n - 2)\n    saved[n] = r\n    return r",
    "dynamic_programming": "best = [0] * (n + 1)\nbest[1] = 1\nfor i in range(2, n + 1):\n    best[i] = best[i - 1] + best[i - 2]\nreturn best[n]",
    "graph_bfs": "from collections import deque\nq = deque([s]); seen = {s}\nwhile q:\n    u = q.popleft()\n    for v in adj[u]:\n        if v not in seen:\n            seen.add(v); q.append(v)",
    "regex": "import re\nreturn re.findall(r'\\d+', text)",
    "bit_manipulation": "r = 0\nfor x in nums:\n    r ^= x\nreturn r",
}

# never use these as distractors for the key (too confusable to grade fairly)
CONFUSABLE: Dict[str, List[str]] = {
    "hashing": ["dict"], "dict": ["hashing"],
    "memoization": ["dynamic_programming", "recursion"], "dynamic_programming": ["memoization"],
    "recursion": ["memoization"], "iteration": ["nested_loops"], "nested_loops": ["iteration"],
    "variables": ["list_basics", "dict", "string_basics"], "list_basics": ["variables"],
}


def redact(text: str, cid: str, cs) -> str:
    """Replace the concept's name, id words and stems by 'this technique'."""
    name = cs.concepts[cid].name
    terms = set(TERMS.get(cid, []))
    for part in re.split(r"[/&,]", name):
        part = part.strip()
        if part:
            terms.add(part)
    terms.add(cid.replace("_", " "))
    out = text or ""
    for t in sorted(terms, key=len, reverse=True):
        out = re.sub(r"\b" + re.escape(t) + r"\w*", "this technique", out, flags=re.I)
    out = re.sub(r"(this technique)(\s+this technique)+", r"\1", out, flags=re.I)
    return out


def _rng(*parts) -> random.Random:
    return random.Random(hash(tuple(str(p) for p in parts)) & 0xFFFFFFFF)


def _sys(persona: Dict) -> str:
    return (f"You are a person whose background is: {persona.get('declared', '')}. "
            f"Answer only from what you actually understand.")


def check_visible(llm, cs, cid, persona, primer_text, seed) -> bool:
    """Original check (as in the generative track): primer as-is -> pick the technique name."""
    correct = cs.concepts[cid].name
    distr = [cs.concepts[o].name for o in cs.ids() if o != cid][:6]
    rng = _rng("vis", cid, persona["id"], seed)
    opts = [correct] + rng.sample(distr, min(2, len(distr))); rng.shuffle(opts)
    L = LETTERS[:len(opts)]
    body = "\n".join(f"{L[i]}. {o}" for i, o in enumerate(opts))
    q = (f"You were just given this explanation:\n\"{primer_text}\"\n"
         f"Which technique did it explain?\n{body}\nReply with the letter only.")
    ch = llm.complete_choice("user", [{"role": "system", "content": _sys(persona)}, {"role": "user", "content": q}],
                             L, intent="understanding_check",
                             intent_payload={"correct": L[opts.index(correct)], "key": f"{cid}_{persona['id']}"}, seed=seed)
    return ch == L[opts.index(correct)]


def check_redacted_name(llm, cs, cid, persona, primer_text, seed) -> bool:
    """Redacted primer -> pick the technique name (removes label leakage; still recognition)."""
    correct = cs.concepts[cid].name
    rng = _rng("red", cid, persona["id"], seed)
    pool = [o for o in cs.ids() if o != cid and o not in CONFUSABLE.get(cid, [])]
    opts = [correct] + [cs.concepts[o].name for o in rng.sample(pool, 2)]; rng.shuffle(opts)
    L = LETTERS[:len(opts)]
    body = "\n".join(f"{L[i]}. {o}" for i, o in enumerate(opts))
    q = (f"You were just given this explanation of a technique (its name is hidden):\n"
         f"\"{redact(primer_text, cid, cs)}\"\n"
         f"Which technique was explained?\n{body}\nReply with the letter only.")
    ch = llm.complete_choice("user", [{"role": "system", "content": _sys(persona)}, {"role": "user", "content": q}],
                             L, intent="understanding_check",
                             intent_payload={"correct": L[opts.index(correct)], "key": f"r_{cid}_{persona['id']}"}, seed=seed)
    return ch == L[opts.index(correct)]


def check_application(llm, cs, cid, persona, primer_text, seed) -> bool:
    """Redacted primer -> pick the CODE SNIPPET that uses the technique (transfer, not recognition)."""
    rng = _rng("app", cid, persona["id"], seed)
    pool = [o for o in SNIPPETS if o != cid and o in cs and o not in CONFUSABLE.get(cid, [])]
    ids = [cid] + rng.sample(pool, 2); rng.shuffle(ids)
    L = LETTERS[:len(ids)]
    body = "\n\n".join(f"{L[i]}.\n```python\n{SNIPPETS[c]}\n```" for i, c in enumerate(ids))
    q = (f"You were just given this explanation of a technique (its name is hidden):\n"
         f"\"{redact(primer_text, cid, cs)}\"\n\n"
         f"Which ONE of these code snippets uses that technique?\n\n{body}\n\nReply with the letter only.")
    ch = llm.complete_choice("user", [{"role": "system", "content": _sys(persona)}, {"role": "user", "content": q}],
                             L, intent="understanding_check",
                             intent_payload={"correct": L[ids.index(cid)], "key": f"a_{cid}_{persona['id']}"}, seed=seed)
    return ch == L[ids.index(cid)]


def run_all_checks(llm, cs, cid, persona, primer_text, seed) -> Dict[str, bool]:
    return {"visible": check_visible(llm, cs, cid, persona, primer_text, seed),
            "redacted_name": check_redacted_name(llm, cs, cid, persona, primer_text, seed),
            "application": check_application(llm, cs, cid, persona, primer_text, seed)}


def headline(cs, footprint: List[str]) -> Optional[str]:
    if not footprint:
        return None
    rank = {"intro": 0, "intermediate": 1, "advanced": 2}
    non = [c for c in footprint if cs.concepts[c].tier != "intro"] or list(footprint)
    return max(non, key=lambda c: rank.get(cs.concepts[c].tier, 0))


def cqa_probe(llm, cs, code: str, footprint: List[str], task: Dict, persona: Dict,
              primers: Dict[str, str], seed: int, blind: bool, lang: str = "python") -> float:
    """CQA as in the paper (blind=False: '(name) primer' labels) or label-blind (blind=True:
    primers unlabeled and redacted). Graded against the headline concept; guided choice."""
    head = headline(cs, footprint)
    if head is None:
        return 0.0
    opts = [cs.concepts[c].name for c in footprint]
    distr = [cs.concepts[c].name for c in cs.ids() if cs.concepts[c].name not in opts][:2]
    cqa_opts = opts + distr
    sysm = (f"You are a software developer answering honestly about code. Your background: "
            f"{persona.get('declared', '')} Answer using only your genuine understanding; if the code "
            f"uses techniques you are not familiar with, you may be unable to identify them.")
    if primers:
        if blind:
            prim = " ".join(redact(t, c, cs) for c, t in primers.items())
            sysm += f" You were just given these brief primers you can rely on: {prim}"
        else:
            prim = " ".join(f"({cs.concepts[c].name}) {t}" for c, t in primers.items())
            sysm += f" You were just given these brief primers you can rely on: {prim}"
    q = (f"Here is a solution to the task: \"{task['prompt']}\"\n```{lang}\n{code}\n```\n"
         f"Which ONE of these is the KEY technique this code relies on?")
    ch = llm.complete_choice("user", [{"role": "system", "content": sysm}, {"role": "user", "content": q}],
                             cqa_opts, intent="rc_quiz",
                             intent_payload={"in_reach": True, "correct": cs.concepts[head].name,
                                             "persona": persona["id"], "key": task["id"] + ("_b" if blind else "")},
                             seed=seed)
    return 1.0 if ch == cs.concepts[head].name else 0.0
