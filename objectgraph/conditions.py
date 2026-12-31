"""The teams compared in the pilot. Every condition returns one label per duty
of the same duty graph; the orchestrator, prompts and token cap are identical.

  G2  single agent (with the design)
  G4  random team with the same group sizes as the reference team; for
      projects where the criterion says k*=1, the reference sizes are those
      of one-agent-per-class (so "split vs don't split" can be tested)
  GC  one agent per class
  G6  Infomap partition of the same duty graph (Co-Coder's partitioner)
  G7  the criterion (average linkage + MQ, k*)
  G8  LLM Architect team (CodeTeam-style; built in pipeline.run_condition, needs a model call)

Added for Experiment 3 (plan v1.13, Dec 2026 revision):
  G4a class-atomic random team: whole classes (units) are dealt at random into
      the same number of agents, with the same number of classes per agent as
      the reference team, so no class is split (G4 splits classes, which can
      raise cost on its own)
  Hm  the criterion's own hierarchy cut at k* - 1 agents   (size sensitivity)
  Hp  the criterion's own hierarchy cut at k* + 1 agents   (size sensitivity;
      for k* = 1 this is the best two-agent split, the split alternative)

Added for Experiment 6 (plan v1.20):
  H2  the criterion's own hierarchy cut at exactly 2 agents (the best two-agent split), so that one agent
      can be compared with a two-agent split on team projects whose k* is larger than 2
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import adjusted_rand_score

from .criterion import select_k, all_cuts

CONDITIONS = ["G2", "G4", "GC", "G6", "G7"]
EXTRA = ["G4a", "Hm", "Hp"]          # Experiment 3 only; never change the original five
DESCRIPTION = {
    "G2": "single agent",
    "G4": "random team, same sizes",
    "GC": "one agent per class",
    "G6": "Infomap team (Co-Coder-style)",
    "G7": "criterion team (ours)",
    "G8": "LLM Architect team (CodeTeam-style)",
    "G4a": "class-atomic random team, same number of agents",
    "Hm": "criterion hierarchy at k* - 1",
    "Hp": "criterion hierarchy at k* + 1",
    "H2": "criterion hierarchy cut at 2 agents",
    "G2c": "single agent with interface contract",
    "G7c": "criterion team with interface contract",
}


def class_labels(graph) -> np.ndarray:
    classes = sorted(set(graph.owner))
    return np.array([classes.index(o) for o in graph.owner])


def infomap_labels(W: np.ndarray, seed: int) -> np.ndarray:
    import warnings
    import infomap
    n = W.shape[0]
    if n == 1 or W.sum() == 0:
        return np.zeros(n, dtype=int)
    im = infomap.Infomap(silent=True, two_level=True, seed=seed)
    for i in range(n):
        im.add_node(i)
    for i in range(n):
        for j in range(i + 1, n):
            if W[i, j] > 0:
                im.add_link(i, j, float(W[i, j]))
    im.run()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mods = im.get_modules()
    lab = np.array([mods[i] for i in range(n)])
    return np.unique(lab, return_inverse=True)[1]


def same_partition(a: np.ndarray, b: np.ndarray) -> bool:
    return len(a) == len(b) and adjusted_rand_score(a, b) > 0.999999


def random_labels(reference: np.ndarray, avoid: list[np.ndarray], seed: int, tries: int = 1000) -> np.ndarray:
    """Shuffle the reference labels (same group sizes); redraw if the result
    equals any partition in `avoid` (e.g. the criterion's own team)."""
    rng = np.random.default_rng(seed)
    for _ in range(tries):
        lab = rng.permutation(reference)
        if not any(same_partition(lab, x) for x in avoid):
            return lab
    return lab  # tiny graphs may have no different partition; caller records this


def class_atomic_random(owner: list[str], reference: np.ndarray, seed: int,
                        avoid: list[np.ndarray] = (), tries: int = 1000) -> np.ndarray:
    """Deal whole classes at random into the reference team's groups, keeping the
    number of classes per group; the reference team must not split a class."""
    classes = sorted(set(owner))
    cls_of = np.array([classes.index(o) for o in owner])
    group_of_class = {c: int(reference[cls_of == c][0]) for c in range(len(classes))}
    slots = np.array([group_of_class[c] for c in range(len(classes))])
    rng = np.random.default_rng(seed)
    lab = reference.copy()
    for _ in range(tries):
        perm = rng.permutation(slots)
        lab = perm[cls_of]
        if not any(same_partition(lab, x) for x in avoid):
            return lab
    return lab


def build_conditions(graph, lam: float = 0.0, seed: int = 20261121) -> dict[str, dict]:
    n = graph.n
    k_star, g7, _ = select_k(graph.W, lam)
    gc = class_labels(graph)
    ref = g7 if k_star > 1 else gc
    out = {
        "G2": np.zeros(n, dtype=int),
        "G7": g7,
        "GC": gc,
        "G6": infomap_labels(graph.W, seed),
    }
    out["G4"] = random_labels(ref, [g7, gc], seed)
    cuts = all_cuts(graph.W)
    out["Hm"] = cuts[max(k_star - 1, 1)]
    out["Hp"] = cuts[min(k_star + 1, n)]
    atomic_ref = g7 if k_star > 1 else out["Hp"]
    owner = np.array(graph.owner)
    if any(len(set(atomic_ref[owner == o])) > 1 for o in set(graph.owner)):
        # plan v1.14: the best two-agent cut splits a class, so deal whole classes instead, with the
        # classes as evenly spread as possible; with a single class no class-atomic split exists
        classes = sorted(set(graph.owner))
        if len(classes) >= 2:
            k_ref = min(int(len(np.unique(atomic_ref))), len(classes))
            per = [len(classes) // k_ref + (1 if i < len(classes) % k_ref else 0) for i in range(k_ref)]
            slot = np.repeat(np.arange(k_ref), per)
            atomic_ref = slot[[classes.index(o) for o in graph.owner]]
        else:
            atomic_ref = np.zeros(n, dtype=int)
    out["G4a"] = class_atomic_random(graph.owner, atomic_ref, seed, [g7, atomic_ref] if k_star > 1 else [])
    res = {}
    for name in CONDITIONS + EXTRA:
        lab = out[name]
        dup = next((o for o in CONDITIONS + EXTRA if o != name and o in res and same_partition(lab, out[o])), None)
        res[name] = {"labels": lab, "k": int(len(set(lab.tolist()))), "same_as": dup}
    h2 = cuts[2] if n >= 2 else np.zeros(n, dtype=int)     # Experiment 6; added after the others, so nothing above changes
    res["H2"] = {"labels": h2, "k": int(len(set(h2.tolist()))),
                 "same_as": next((o for o in CONDITIONS + EXTRA if same_partition(h2, out[o])), None)}
    res["_meta"] = {"k_star": int(k_star), "random_reference": "G7" if k_star > 1 else "GC",
                    "atomic_reference": "G7" if k_star > 1 else "Hp", "seed": seed}
    return res
