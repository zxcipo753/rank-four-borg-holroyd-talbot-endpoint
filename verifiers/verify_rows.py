"""Finite arithmetic and transversal counts for the three-cover row theorem."""
from itertools import combinations, product


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def covers_of_pattern(edges):
    vertices = frozenset().union(*edges)
    check(len(frozenset(edges)) == len(edges), "duplicate cover pairs")
    check(all(len(edge) == 2 and all(isinstance(v, int) and 0 <= v < 6 for v in edge)
              for edge in edges), "invalid cover pair")
    minimal = []
    for size in (1, 2, 3):
        for seq in combinations(sorted(vertices), size):
            candidate = frozenset(seq)
            if all(candidate & edge for edge in edges) and not any(
                    sub <= candidate for sub in minimal):
                minimal.append(candidate)
    return minimal


def test_patterns():
    pair = lambda a, b: frozenset((a, b))
    matching = (pair(0, 1), pair(2, 3))
    old_pairs = set(map(frozenset, combinations(range(4), 2))) - set(matching)
    for extra in combinations(old_pairs, 2):
        small = covers_of_pattern(matching + extra)
        sizes = sorted(map(len, small))
        check(sizes in ([2, 2], [2, 2, 3]), "four-cover graph classification")
    for third, costs in ((pair(0, 2), (9, 12)),
                         (pair(0, 4), (8, 10)),
                         (pair(4, 5), (8, 8))):
        minimal = covers_of_pattern(matching + (third,))
        totals = tuple(sum(d if len(s) == 2 else 1 for s in minimal) for d in (3, 4))
        check(totals == costs, "third two-cover bound")
    board = tuple(map(frozenset, combinations(range(9), 3)))
    left, right = frozenset(range(3)), frozenset(range(3, 6))
    cross = [pair(i, j) for i in left for j in right]
    check(len(board) == len(set(board)) == 84 and len(set(cross)) == 9, "board size")
    check(max(sum(bool(c & t) for c in cross) for t in board if t not in (left, right)) == 7,
          "third triple alongside disjoint triples")
    check(max(min(6 + internal, 9 - internal) for internal in range(4)) == 7,
          "intersecting two-cover count")


def test_simplex_endpoints():
    fixed_five = frozenset(range(5))
    for width, star_size in ((7, 20), (8, 35)):
        ground = range(width)
        faces = tuple(frozenset(face) for face in combinations(ground, 4))
        chosen = faces
        if width == 8:
            chosen = tuple(face for face in faces if len(face & fixed_five) >= 3)
        check(len(faces) == len(set(faces)) and len(chosen) == 35, "simplex family size")
        check(all(a & b for a, b in combinations(chosen, 2)), "disjoint simplex selections")
        if width == 8:
            cover_sizes = [k for k in range(1, 4)
                           if any(all(set(c) & f for f in chosen) for c in combinations(ground, k))]
            check(cover_sizes == [3], "majority family covering number")
            pairs = {frozenset((face, frozenset(ground) - face)) for face in faces}
            check(len(pairs) == 35 and all(len(p & set(chosen)) == 1 for p in pairs),
                  "complementary-pair extremizers")
        check(not frozenset.intersection(*chosen), "unexpected common vertex")
        check(all(sum(v in f for f in faces) == star_size for v in ground), "simplex star size")


def two_covers(e, cap):
    check(e >= 1 and cap in (3, 4), "invalid row parameters")
    if e <= 2:
        return 9
    if cap == 3:
        if e <= 8:
            return 7
        if e == 9:
            return 6
        return 3 if e <= 12 else 1
    if e <= 10:
        return 7
    if e <= 13:
        return 3
    return 2 if e <= 16 else 1


def low_rows(d):
    check(d in (3, 4), "invalid degree cap")
    for e in range(1, 3*d + 1):
        if e <= d:
            g = 12
        else:
            g = 4 + (4 if e <= 2*d else 0)
        yield (1, e, g)
    for e in range(2, 6*d + 1):
        yield (2, e, min(12, two_covers(e, d)))


def test_costs():
    # The tuple entries are a row's covering number, size and opposite size.
    low = tuple(low_rows(4))
    improved = tuple(low_rows(3))
    check(len(low) == len(set(low)) and len(improved) == len(set(improved)),
          "duplicate row type")
    ordinary = []
    for rows in product(low, repeat=3):
        if any(e >= 19 and any(other_e > 14 for j, (_, other_e, _) in enumerate(rows)
                               if i != j) for i, (_, e, _) in enumerate(rows)):
            continue
        ordinary.append(sum(e + g for _, e, g in rows))
    check(max(ordinary) == 59, "zero high rows")
    brackets = {1: 0, 2: 0, 3: 0, 4: 0}
    for p in range(1, 35):
        for (tau_q, q, gq), (tau_r, r, gr) in product(improved, repeat=2):
            if p > 20 and max(q, r) >= 16:
                continue
            if p == 28 and max(q, r) > 6:
                continue
            if p >= 29:
                if max(q, r) > 2 or q == r == 1:
                    continue
                if (tau_q == 1 and q > 1) or (tau_r == 1 and r > 1):
                    continue
            group = 1 if p <= 20 else 2 if p <= 27 else 3 if p == 28 else 4
            brackets[group] = max(brackets[group], p + q + gq + r + gr)
    check(brackets == {1: 58, 2: 59, 3: 58, 4: 58}, "one high row")
    check(max(3 * 18, 2 * 18 + 19, 27 + 2 * 9 + 12) == 57, "two or three high rows")
    print("Zero, one, and at least two covering-three rows: costs <= 59, 59, 57.")
    print("No heavy triple: <=63 selected four-sets. The row bound is independent of the host.")


if __name__ == "__main__":
    test_patterns()
    test_simplex_endpoints()
    test_costs()
