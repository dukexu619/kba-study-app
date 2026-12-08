"""M5 - Knowledge footprint extractor.

Given a candidate action (a solution path with a `footprint` field), returns the set
of concepts the user is required to understand. Distinguishes 'implementation-only'
concepts from 'understanding-required' ones via the task's ownership flags:

  * ownership includes 'maintain_code'     -> code-level concepts count
  * ownership includes 'explain_to_others' -> method-level concepts count
  * otherwise ('result_only')              -> only headline method concepts count

For the pilot, task authors pre-label each path's footprint; this module applies the
ownership filter. When a real LLM backend is present it can additionally extract
concepts from free-form generated text (intent="footprint").
"""
from __future__ import annotations

from typing import Dict, List, Set

from .concept_space import ConceptSpace

# concepts that are purely tooling/implementation (only required if user maintains code)
IMPLEMENTATION_CONCEPTS = {"pandas", "plotting"}


def extract_footprint(path: Dict, ownership: List[str], cs: ConceptSpace) -> List[str]:
    raw = [c for c in path.get("footprint", []) if c in cs]
    owns_code = "maintain_code" in ownership
    result: Set[str] = set()
    for c in raw:
        if c in IMPLEMENTATION_CONCEPTS and not owns_code:
            continue
        result.add(c)
    # if the user only wants the result and nothing to maintain/explain, headline only
    if ownership == ["result_only"] or not ownership:
        # keep just the single most-advanced concept as the headline method
        if raw:
            advanced = _most_advanced(raw, cs)
            return [advanced]
    return sorted(result)


def _most_advanced(cids: List[str], cs: ConceptSpace) -> str:
    order = {"intro": 0, "intermediate": 1, "advanced": 2}
    return max(cids, key=lambda c: order.get(cs.concepts[c].tier, 0))
