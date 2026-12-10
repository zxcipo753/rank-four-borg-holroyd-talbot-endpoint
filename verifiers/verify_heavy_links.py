"""Finite graph and residue checks for the saturated spanning-pair argument."""
from collections import Counter
from itertools import combinations
from math import comb


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def subcubic_triple_covers():
    # For a fixed three-cover, each exterior vertex has one of seven
    # nonempty neighbourhoods inside it. Multiplicities quotient only twins.
    core = (0, 1, 2)
    types = tuple(s for n in (1, 2, 3) for s in combinations(core, n))
    check(len(types) == len(set(types)) == 7, "neighbourhood types")
    internal = tuple(combinations(core, 2))
    hist = {m: Counter() for m in (7, 8, 9)}

    def visit(remaining, edges, next_vertex):
        sizes = Counter(v for edge in edges for v in edge)
        check(len(edges) == len(set(edges)) and
              all(len(e) == 2 and len(set(e)) == 2 and 0 <= min(e) <= max(e) < next_vertex
                  for e in edges), "invalid graph")
        check(all(v <= 3 for v in sizes.values()), "degree cap")
        if not remaining:
            if len(edges) not in hist:
                return
            used = sorted(sizes)
            h = sum(all(i in t or j in t for i, j in edges) for t in combinations(used, 3))
            hist[len(edges)][h] += 1
            return
        neighbours, *rest = remaining
        cap = min(3 - sizes[v] for v in neighbours)
        for count in range(cap + 1):
            extra = tuple((v, u) for u in range(next_vertex, next_vertex + count)
                          for v in neighbours)
            visit(rest, edges + extra, next_vertex + count)

    for n in range(4):
        for es in combinations(internal, n):
            visit(types, es, 3)
    expected = {7: {1: 78, 2: 138, 3: 15}, 8: {1: 132, 2: 3}, 9: {1: 38, 2: 1}}
    check(hist == expected, "subcubic three-cover census")
    print("Subcubic graphs with a specified three-cover: 231, 135, 39 boards at 7, 8, 9 edges.")
    print("Maximum numbers of three-covers:", tuple(max(hist[e]) for e in (7, 8, 9)))


def local_bounds():
    for e in range(8, 16):
        h = 7 if e == 8 else 6 if e == 9 else 3 if e <= 12 else 1
        check(e - 1 + h <= 15, "pair link too large")
    check(all(10 + 4 * (n - 5) - comb(n - 5, 2) >= 17 for n in (7, 8, 9)),
          "five-clique lower bound")
    check(4 * 10 // 2 >= 20, "minimum-degree tail")
    for delta in range(75, 82):
        check(65 + delta // 7 <= delta, "single exceptional heavy triple")
    for overlap in (0, 1, 2):
        first = frozenset(range(3))
        second = frozenset(range(overlap)) | frozenset(range(3, 6 - overlap))
        edges = set(combinations(sorted(first), 2)) | set(combinations(sorted(second), 2))
        check(len(first | second) + 2 * (6 - len(edges)) <= 6,
              "support of two triangles with six edges")
    print("Clique, missing-triangle and exceptional-triple bounds passed.")


if __name__ == "__main__":
    subcubic_triple_covers()
    local_bounds()
