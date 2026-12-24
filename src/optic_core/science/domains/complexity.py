"""Small deterministic information and graph-complexity measures."""
from __future__ import annotations
import math
from collections import deque
from typing import Iterable, Hashable
from itertools import islice


def shannon_entropy(probabilities: Iterable[float], *, base: float = 2.0) -> float:
    values = tuple(islice(iter(probabilities), 100_001))
    if not values or len(values) > 100_000:
        raise ValueError("probabilities must contain between 1 and 100000 values")
    if isinstance(base, bool) or not isinstance(base, (int, float)) or not math.isfinite(base) or base <= 1:
        raise ValueError("entropy base must be finite and greater than one")
    if any(isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or p < 0 for p in values):
        raise ValueError("probabilities must be finite and non-negative")
    total = sum(values)
    if not math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("probabilities must sum to one")
    return -sum(p * math.log(p, base) for p in values if p > 0)


def graph_summary(nodes: Iterable[Hashable], edges: Iterable[tuple[Hashable, Hashable]]) -> dict[str, float | int]:
    node_list = tuple(islice(iter(nodes), 100_001))
    if len(node_list) > 100_000:
        raise ValueError("nodes must be unique and capped at 100000")
    try:
        unique_count = len(set(node_list))
    except TypeError as exc:
        raise ValueError("graph nodes must be hashable") from exc
    if unique_count != len(node_list):
        raise ValueError("nodes must be unique and capped at 100000")
    node_set = set(node_list)
    adjacency = {node: set() for node in node_list}
    edge_count = 0
    for edge_index, edge in enumerate(islice(iter(edges), 1_000_001)):
        if edge_index >= 1_000_000:
            raise ValueError("edges are capped at 1000000")
        if not isinstance(edge, (tuple, list)) or len(edge) != 2:
            raise ValueError("each edge must reference two known nodes")
        try:
            endpoints_known = edge[0] in node_set and edge[1] in node_set
        except TypeError as exc:
            raise ValueError("graph edge endpoints must be hashable") from exc
        if not endpoints_known or edge[0] == edge[1]:
            raise ValueError("each edge must connect two distinct known nodes")
        if edge[1] not in adjacency[edge[0]]:
            adjacency[edge[0]].add(edge[1])
            edge_count += 1
    degrees = [len(v) for v in adjacency.values()]
    visited: set[Hashable] = set()
    components = 0
    # Weak components for directed input, since both directions are relevant to connectivity.
    undirected = {node: set(neighbours) for node, neighbours in adjacency.items()}
    for src, neighbours in adjacency.items():
        for dst in neighbours:
            undirected[dst].add(src)
    for node in node_list:
        if node in visited:
            continue
        components += 1
        queue = deque([node])
        visited.add(node)
        while queue:
            current = queue.popleft()
            for nxt in undirected[current]:
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
    n = len(node_list)
    possible = n * (n - 1)
    return {"nodes": n, "edges": edge_count, "weak_components": components,
            "mean_out_degree": sum(degrees) / n if n else 0.0,
            "directed_density": edge_count / possible if possible else 0.0}
