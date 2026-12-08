"""M2 - Concept space: concept库 + prerequisite DAG + embeddings.

Provides nearest-neighbour lookup (for the emb term of the familiarity scorer),
prerequisite queries (for the prereq term and scaffold path planning), and a DAG
acyclicity check.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class Concept:
    id: str
    name: str
    tier: str
    emb: List[float]


@dataclass
class ConceptSpace:
    concepts: Dict[str, Concept]
    prereqs: Dict[str, List[str]]          # concept -> list of its direct prerequisites
    _dependents: Dict[str, List[str]] = field(default_factory=dict)

    # ---- construction -----------------------------------------------------
    @classmethod
    def load(cls, concepts_path: str, edges_path: str) -> "ConceptSpace":
        with open(concepts_path, encoding="utf-8") as f:
            cdata = json.load(f)
        with open(edges_path, encoding="utf-8") as f:
            edata = json.load(f)
        concepts = {
            c["id"]: Concept(c["id"], c["name"], c["tier"], c["emb"])
            for c in cdata["concepts"]
        }
        prereqs: Dict[str, List[str]] = {cid: [] for cid in concepts}
        dependents: Dict[str, List[str]] = {cid: [] for cid in concepts}
        for a, b in edata["edges"]:            # A is prerequisite for B
            if a not in concepts or b not in concepts:
                raise ValueError(f"edge references unknown concept: {a}->{b}")
            prereqs[b].append(a)
            dependents[a].append(b)
        cs = cls(concepts=concepts, prereqs=prereqs, _dependents=dependents)
        cs._assert_acyclic()
        return cs

    # ---- queries ----------------------------------------------------------
    def __contains__(self, cid: str) -> bool:
        return cid in self.concepts

    def ids(self) -> List[str]:
        return list(self.concepts.keys())

    def direct_prereqs(self, cid: str) -> List[str]:
        return list(self.prereqs.get(cid, []))

    def all_prereqs(self, cid: str) -> List[str]:
        """Transitive closure of prerequisites (ancestors in the DAG)."""
        seen, stack = set(), list(self.prereqs.get(cid, []))
        while stack:
            p = stack.pop()
            if p in seen:
                continue
            seen.add(p)
            stack.extend(self.prereqs.get(p, []))
        return list(seen)

    def cosine(self, a: str, b: str) -> float:
        va, vb = self.concepts[a].emb, self.concepts[b].emb
        dot = sum(x * y for x, y in zip(va, vb))
        na = math.sqrt(sum(x * x for x in va)) or 1e-9
        nb = math.sqrt(sum(y * y for y in vb)) or 1e-9
        return dot / (na * nb)

    def neighbours(self, cid: str, k: int = 5) -> List[Tuple[str, float]]:
        sims = [(o, self.cosine(cid, o)) for o in self.concepts if o != cid]
        sims.sort(key=lambda t: t[1], reverse=True)
        return sims[:k]

    def scaffold_path(self, cid: str, known: set, max_hops: int) -> Optional[List[str]]:
        """Shortest chain of *unknown* prerequisites the user must cross to reach cid,
        starting from concepts they already know. Returns the ordered list of concepts
        to teach (excluding cid), or None if the gap exceeds max_hops."""
        # BFS backward over unknown prerequisites
        missing = [p for p in self.all_prereqs(cid) if p not in known]
        # order by tier then by DAG depth so we teach foundational ones first
        depth = self._depths()
        missing.sort(key=lambda c: depth.get(c, 0))
        if len(missing) > max_hops:
            return None
        return missing

    # ---- internals --------------------------------------------------------
    def _assert_acyclic(self):
        color = {c: 0 for c in self.concepts}  # 0=white 1=gray 2=black

        def visit(u):
            color[u] = 1
            for v in self._dependents.get(u, []):
                if color[v] == 1:
                    raise ValueError(f"prerequisite graph has a cycle involving {u}->{v}")
                if color[v] == 0:
                    visit(v)
            color[u] = 2

        for c in self.concepts:
            if color[c] == 0:
                visit(c)

    def _depths(self) -> Dict[str, int]:
        memo: Dict[str, int] = {}

        def d(c):
            if c in memo:
                return memo[c]
            ps = self.prereqs.get(c, [])
            memo[c] = 0 if not ps else 1 + max(d(p) for p in ps)
            return memo[c]

        return {c: d(c) for c in self.concepts}


def default_space(data_dir: str) -> ConceptSpace:
    return ConceptSpace.load(
        os.path.join(data_dir, "concept_space", "concepts.json"),
        os.path.join(data_dir, "concept_space", "prereq_edges.json"),
    )
