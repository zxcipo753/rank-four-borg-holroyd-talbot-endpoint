"""Local pair-link arithmetic and an explicit 17-point obstruction to M >= e."""
from collections import Counter
from itertools import combinations
from math import comb


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def subset(points, rank, width):
    entries = tuple(points)
    check(len(entries) == len(set(entries)) == rank, 'subset repeated a label or has the wrong rank')
    check(all(isinstance(i, int) and 0 <= i < width for i in entries), 'label out of range')
    return frozenset(entries)


def level(points, rank):
    return {frozenset(p) for p in combinations(sorted(points), rank)}


def missing_patterns():
    local = set(range(6))
    pairs, triples = level(local, 2), level(local, 3)
    triangles = {t: level(t, 2) for t in triples}
    check(len(triangles) == 20, 'incomplete triangle list')
    for count in range(6):
        maximum = 0
        for edges in combinations(pairs, count):
            missing = set(edges)
            check(len(missing) == count, 'duplicate missing pair')
            contained = [t for t, inside in triangles.items() if inside <= missing]
            maximum = max(maximum, len(contained))
            for first, second in combinations(contained, 2):
                check(len(first & second) == 2 and level(first, 2) | level(second, 2) == missing,
                      'five edges with two triangles must be a diamond')
        check(maximum == (2 if count == 5 else int(count >= 3)), 'unexpected triangle maximum')
    check(2 * (comb(6, 2) + comb(6, 3)) == 70, 'two-block degree bound')
    check(comb(7, 2) + comb(7, 3) == 56, 'seven-point degree bound')


def seven_defects():
    core = {0, 1}
    old = set(range(2, 6))
    base = core | old
    for h in range(5):
        shared = set(range(2, 2 + h)) | set(range(6, 12 - h))
        check(len(shared) == 6 and len(shared & old) == h, 'bad six-set')
        tails = level(base, 3) | level(shared | {0}, 3) | level(shared | {1}, 3)
        capacity = len(tails)
        degree = 25 - comb(h, 2)
        check(capacity == 70 - comb(h, 3) - 2 * comb(h, 2), 'two-facet capacity')
        check(all(sum(i in q for q in tails) == degree for i in core), 'marked incidence')
        if capacity > 55:
            check(h <= 3 and 8 * degree <= 3 * (capacity - 1), 'marked marginal bound')
    check(4 * (4 + 2 + 1) * 2 < 59, 'exclusive row arithmetic')


def subcubic_seven():
    # Fix a three-cover 0,1,2. Outside points have one of seven nonempty
    # neighbourhoods in it. Nondecreasing types cover all ways to name them.
    marked = tuple(range(3))
    cover_pairs = tuple(combinations(marked, 2))
    maximum = 0
    boards = 0

    def visit(edges, types, remaining, minimum_type):
        nonlocal maximum, boards
        degrees = Counter(t for edge in edges for t in edge)
        check(max(degrees.values(), default=0) <= 3, 'subcubic invariant')
        if remaining == 0:
            check(len(edges) == len(set(edges)) == 7, 'graph edge count')
            vertices = set().union(*edges)
            candidates = level(vertices, 3)
            valid = sum(all(q & edge for edge in edges) for q in candidates)
            maximum = max(maximum, valid)
            boards += 1
            return
        for kind in range(minimum_type, 8):
            neighbors = tuple(i for i in marked if (kind >> i) & 1)
            if len(neighbors) > remaining or any(degrees[i] == 3 for i in neighbors):
                continue
            outside = 3 + len(types)
            fresh = tuple(frozenset((i, outside)) for i in neighbors)
            visit(edges + fresh, types + (kind,), remaining - len(fresh), kind)

    for n in range(4):
        for chosen in combinations(cover_pairs, n):
            visit(tuple(frozenset(e) for e in chosen), (), 7 - n, 1)
    check(boards == 231 and maximum == 3, 'subcubic seven-edge three-cover census')


def witness():
    width = 17
    ground = set(range(width))
    x, y, z, v = range(4)
    side = subset((4, 5, 6), 3, width)
    core = subset((x, y, z), 3, width)
    host = subset((*core, v, *side, 7), 8, width)
    full_blocks = ((7, 8, 9), (10, 11, 12), (13, 14, 15), (14, 15, 16))
    short_blocks = ((7, 8, 9), (8, 9, 10))
    facets = {host}
    selected = {core | {p} for p in host - core}
    for t in core:
        blocks = short_blocks if t == z else full_blocks
        choices = set(range(7, 11 if t == z else 17))
        check(set().union(*(set(b) for b in blocks)) == choices, 'uncovered extension')
        for qblock in blocks:
            f = subset((t, v, *side, *qblock), 8, width)
            check(f not in facets, 'repeated facet')
            facets.add(f)
        selected.add(subset((t, *side), 4, width))
        for s in side:
            for w in choices:
                selected.add(subset((t, v, s, w), 4, width))
    faces = set().union(*(level(f, 4) for f in facets))
    check(len(facets) == 11 and set().union(*facets) == ground, 'host size')
    check(len(selected) == 80 and selected <= faces, 'selection size or hosting')
    check(all(a & b for a, b in combinations(selected, 2)), 'nonintersecting pair')
    check(all(a & core for a in selected), 'three-cover failed')
    check(all(any(not a & p for a in selected) for p in level(ground, 2)), 'two-cover occurred')
    degrees = Counter(i for a in faces for i in a)
    check(max(degrees.values()) == 196, 'maximum star')
    check({i for i, d in degrees.items() if d == 196} == side | {v}, 'maximum star centres')
    triples = Counter(q for a in selected for q in level(a, 3))
    heavy = {q for q, cnt in triples.items() if cnt >= 5}
    expected = {core} | {frozenset((t, v, s)) for t in (x, y) for s in side}
    check(heavy == expected and triples[core] == 5, 'heavy triple system')
    for s, second in combinations(side, 2):
        extra = frozenset((z, v, s, second))
        check(extra in faces - selected and all(extra & a for a in selected), 'saturation extension')
        check(triples[frozenset((z, v, s))] == 4, 'previously light saturation triple')
    for p in level(core, 2):
        check({f for f in facets if p <= f} == {host}, 'pair link has extra block')
        misses = sum(p <= a for a in faces - selected)
        defects = sum(not a & p for a in selected)
        check(misses == 10 and defects == (31 if z in p else 13), 'pair counts')


if __name__ == '__main__':
    missing_patterns()
    seven_defects()
    subcubic_seven()
    witness()
    print('Missing graphs up to five edges on a six-block, seven-defect marginals, and 231 subcubic boards verified.')
    print('N = 80, largest star = 196, pair deficits = 10, defect counts = 13, 31, 31.')
