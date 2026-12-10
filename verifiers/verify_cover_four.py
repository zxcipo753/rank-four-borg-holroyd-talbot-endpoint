"""Integer checks for the maximum-triple-degree split for covering number four."""
from itertools import combinations, product


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def mask(labels, width):
    points = tuple(labels)
    check(len(set(points)) == len(points), "repeated point in subset")
    check(all(isinstance(v, int) and 0 <= v < width for v in points), "point out of range")
    return sum(1 << v for v in points)


def minimal_covers(edges, width):
    check(len(set(edges)) == len(edges), "repeated required pair")
    check(all(0 < e < 2**width and bin(e).count('1') == 2 for e in edges),
          "malformed required pair")
    covers = set()
    for s in range(1, 4):
        for labels in combinations(range(width), s):
            f = mask(labels, width)
            if all(f & e for e in edges) and not any(f & c == c for c in covers):
                covers.add(f)
    return covers


def cover_cost(edges, width):
    # A tail containing a minimal transversal of size 1, 2, 3 contributes
    # to a class of size at most 9, 3, 1 respectively (union bound).
    costs = {1: 9, 2: 3, 3: 1}
    return sum(costs[bin(c).count('1')] for c in minimal_covers(edges, width))


def check_cover_patterns():
    width = 6
    pairs = tuple(mask(p, width) for p in combinations(range(width), 2))
    check(len(pairs) == len(set(pairs)) == 15, "pair list is incomplete")
    values = {cover_cost(edge_pair, width) for edge_pair in combinations(pairs, 2)}
    check(values == {12}, "two distinct two-covers did not give the bound 12")
    a, b = mask((0, 1), width), mask((2, 3), width)
    classes = {0: set(), 1: set(), 2: set()}
    for c in pairs:
        if c != a and c != b:
            old = bin(c & (a | b)).count('1')
            check(old in classes, "incorrect intersection class")
            classes[old].add(cover_cost((a, b, c), width))
    check(classes == {0: {8}, 1: {8}, 2: {9}}, "three-cover classification failed")


def two_cover_cap(e):
    if e >= 13:
        return 1
    if e >= 10:
        return 3
    return 9


def check_row_bounds(t):
    check(t in {1, 2, 3}, "unexpected multiplicity")
    cap = 3 * t
    options = set()
    for tau in (1, 2, 3):
        for e in range(1, tau * cap + 1):
            g = cap if tau < 3 else 0
            if tau == 2 and t == 3:
                g = min(g, two_cover_cap(e))
            options.add((tau, e, g))
    check(len(options) == 6 * cap, "missing row parameters")
    best = 0
    for rows in product(options, repeat=3):
        # An opposite singleton tail meets every member of a high row. Its
        # point degrees are bounded by the number of two-covers after deletion.
        if t == 3 and any(tau == 3 and any(j != i and alt_e > 3 * two_cover_cap(e - cap)
                                            for j, (_, alt_e, _) in enumerate(rows))
                          for i, (tau, e, _) in enumerate(rows)):
            continue
        off = {1: 9, 2: 6, 3: 3}[t]
        best = max(best, t + off + sum(e + g for _, e, g in rows))
    expected = {1: 37, 2: 62, 3: 63}
    check(best == expected[t], "wrong row maximum at triple degree " + str(t))
    return best


def main():
    check_cover_patterns()
    degree_one, degree_two, degree_three = (check_row_bounds(t) for t in (1, 2, 3))
    print('Maximum triple degrees 1, 2, 3 give bounds', degree_one, degree_two, degree_three)
    print('Two distinct two-covers give 12; a third alongside disjoint covers gives 8, 8, 9.')


if __name__ == '__main__':
    main()
