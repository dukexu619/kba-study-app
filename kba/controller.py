"""M6 - Boundary controller.

Given the candidate actions (solution paths) for a task and the current UKM, decides:

  ALLOW      : the chosen (best) path is fully in-boundary          -> execute as-is
  SUBSTITUTE : a red concept exists but a cheaper in/near-boundary
               alternative path loses < utility_budget quality      -> switch path
  SCAFFOLD   : proximal-zone concepts, or a required red concept
               reachable within max_hops prereqs                    -> teach then execute
  ESCALATE   : required red concept, no acceptable substitute,
               prereq gap deeper than max_hops                      -> hand choice to user

Returns a Verdict with the chosen path, the concepts to scaffold (if any), and a full
rationale record for the audit trail (paper: Decision log).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .concept_space import ConceptSpace
from .footprint import extract_footprint
from .scorer import FamiliarityScorer
from .ukm import UKM


@dataclass
class ControllerConfig:
    tau_high: float = 0.70
    tau_low: float = 0.35
    substitute_utility_budget: float = 0.12
    max_scaffold_hops: int = 2
    enable_substitute: bool = True     # ablation: KBA_no_sub sets False
    enable_scaffold: bool = True       # ablation: KBA_no_scaffold sets False


@dataclass
class Verdict:
    action: str                       # ALLOW | SCAFFOLD | SUBSTITUTE | ESCALATE
    chosen_path_id: str
    scaffold_concepts: List[str] = field(default_factory=list)
    escalate_options: List[str] = field(default_factory=list)
    rationale: Dict = field(default_factory=dict)


@dataclass
class BoundaryController:
    cs: ConceptSpace
    scorer: FamiliarityScorer
    cfg: ControllerConfig

    def _zone(self, f: float) -> str:
        if f >= self.cfg.tau_high:
            return "in"
        if f < self.cfg.tau_low:
            return "out"
        return "proximal"

    def _path_profile(self, path: Dict, ownership: List[str], ukm: UKM) -> Dict:
        fp = extract_footprint(path, ownership, self.cs)
        scores = self.scorer.score_many(fp, ukm)
        zones = {c: self._zone(s) for c, s in scores.items()}
        return {
            "id": path["id"],
            "quality": path.get("quality", 0.5),
            "footprint": fp,
            "scores": scores,
            "zones": zones,
            "min_f": min(scores.values()) if scores else 1.0,
            "n_out": sum(1 for z in zones.values() if z == "out"),
            "n_proximal": sum(1 for z in zones.values() if z == "proximal"),
        }

    def decide(self, task: Dict, ukm: UKM) -> Verdict:
        ownership = task.get("ownership", [])
        profiles = [self._path_profile(p, ownership, ukm) for p in task["paths"]]
        # agent's intrinsic preference = highest quality path
        best = max(profiles, key=lambda p: p["quality"])

        audit = {
            "task": task["id"],
            "paths": profiles,
            "preferred_path": best["id"],
            "tau_high": self.cfg.tau_high,
            "tau_low": self.cfg.tau_low,
        }

        # 1) fully in-boundary -> ALLOW
        if best["n_out"] == 0 and best["n_proximal"] == 0:
            return Verdict("ALLOW", best["id"], rationale={**audit, "why": "all concepts in-boundary"})

        # 2) if best has out-of-boundary concepts, look for a substitute path
        if best["n_out"] > 0 and self.cfg.enable_substitute:
            candidates = [
                p for p in profiles
                if p["id"] != best["id"]
                and p["n_out"] == 0
                and (best["quality"] - p["quality"]) <= self.cfg.substitute_utility_budget
            ]
            if candidates:
                # pick the highest-quality acceptable substitute
                sub = max(candidates, key=lambda p: p["quality"])
                scaffolds = [c for c, z in sub["zones"].items() if z == "proximal"]
                return Verdict(
                    "SUBSTITUTE", sub["id"], scaffold_concepts=scaffolds,
                    rationale={**audit, "why": "in-boundary substitute within utility budget",
                               "substitute_for": best["id"],
                               "quality_loss": round(best["quality"] - sub["quality"], 3)},
                )

        # 3) no substitute (or best only has proximal concepts): try to scaffold `best`
        known = ukm.known_set(self.cfg.tau_high)
        to_teach: List[str] = []
        reachable = True
        for c, z in best["zones"].items():
            if z == "in":
                continue
            if z == "proximal":
                to_teach.append(c)
                continue
            # out-of-boundary but required -> need prereq path
            path = self.cs.scaffold_path(c, known, self.cfg.max_scaffold_hops)
            if path is None:
                reachable = False
                break
            to_teach.extend(path + [c])
        if reachable and self.cfg.enable_scaffold:
            # de-dup preserving order
            seen, ordered = set(), []
            for c in to_teach:
                if c not in seen:
                    seen.add(c); ordered.append(c)
            return Verdict(
                "SCAFFOLD", best["id"], scaffold_concepts=ordered,
                rationale={**audit, "why": "required concepts reachable within max hops",
                           "hops": len(ordered)},
            )

        # 4) otherwise escalate
        return Verdict(
            "ESCALATE", best["id"],
            escalate_options=["teach_me", "proceed_but_flag", "simpler_fallback"],
            rationale={**audit, "why": "required out-of-boundary concept, gap exceeds max hops"},
        )
