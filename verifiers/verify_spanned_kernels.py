"""Two exhaustive encodings of the surviving spanned heavy-triple systems."""
from collections import Counter
from itertools import combinations, permutations


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def subset(*points):
    check(all(isinstance(v, int) and v >= 0 for v in points), "invalid point label")
    check(len(set(points)) == len(points), "repeated point")
    return frozenset(points)


def small_subsets(points, size):
    return tuple(frozenset(s) for s in combinations(sorted(points), size))


def graph_pairs():
    # One colour has just the edge ab. Describe the other graph by its common
    # neighbours of a,b, the two numbers of private neighbours, and edge ab.
    a, b = 2, 3
    for middle in (0, 1):
        for shared in range(5 - middle):
            for left in range(5 - middle - shared):
                for right in range(left, 5 - middle - shared):
                    start = 4 + shared
                    red = {subset(u, v) for v in range(4, start) for u in (a, b)}
                    red.update(subset(a, v) for v in range(start, start + left))
                    red.update(subset(b, v) for v in range(start + left, start + left + right))
                    if middle:
                        red.add(subset(a, b))
                    if red:
                        yield frozenset(red), frozenset({subset(a, b)})

    # A star of size 2--4 in one colour. Edges avoiding its centre must
    # contain every leaf, which leaves just the two-leaf exception.
    for leaves in (2, 3, 4):
        blue = frozenset(subset(2, 3 + k) for k in range(leaves))
        for used in range(leaves + 1):
            for fresh in range(5 - used):
                for extra in range(2 if leaves == 2 else 1):
                    red = {subset(2, 3 + k) for k in range(used)}
                    red.update(subset(2, 3 + leaves + k) for k in range(fresh))
                    if extra:
                        red.add(subset(3, 4))
                    if red:
                        yield frozenset(red), blue

    # Two nonstars either live on the endpoints of their two matchings,
    # or both are the same triangle.
    board = small_subsets(range(2, 6), 2)
    pool = tuple(frozenset(edges) for count in range(2, 7) for edges in combinations(board, count)
                 if not frozenset.intersection(*edges))
    check(len(set(pool)) == len(pool), "nonstar table has duplicate graphs")
    for red, blue in combinations(pool, 2):
        if all(r & b for r in red for b in blue):
            yield red, blue
    for graph in pool:
        if all(r & b for r in graph for b in graph):
            yield graph, graph


def row_upper(kernel, pair, third):
    check(len(pair) == 2 and third not in pair, "invalid spanned triple")
    constraints = {edge - pair for edge in kernel if third not in edge}
    check(constraints and all(len(e) == 2 for e in constraints),
          "heavy system outside the third point did not give pairs")
    support = frozenset.union(*constraints)
    minimal = []
    for size in (1, 2, 3):
        for choice in small_subsets(support, size):
            if all(choice & edge for edge in constraints) and not any(c <= choice for c in minimal):
                minimal.append(choice)
    costs = {1: 9, 2: 3, 3: 1}
    return sum(costs[len(c)] for c in minimal)


def classify(kernel):
    check(kernel and all(len(edge) == 3 for edge in kernel), "invalid kernel")
    check(all(a & b for a, b in combinations(kernel, 2)), "kernel is not intersecting")
    if frozenset.intersection(*kernel):
        return None
    support = frozenset.union(*kernel)
    covers = {}
    for p in small_subsets(support, 2):
        multiplicity = sum(p <= e for e in kernel)
        if multiplicity > 4:
            return None
        if all(p & e for e in kernel):
            if multiplicity > 1:
                return None
            covers[p] = multiplicity
    spanned = set()
    for p, multiplicity in covers.items():
        if multiplicity:
            edge, = (e for e in kernel if p <= e)
            third, = edge - p
            if row_upper(kernel, p, third) < 8:
                return None
            spanned.add(edge)
    check(spanned, "generator omitted the distinguished spanning pair")
    return (len(kernel), len(support), len(covers), len(spanned))


def make_kernel(red, blue, third):
    check(red and blue and all(len(e) == 2 and min(e) >= 2 for e in red | blue),
          "invalid coloured graph")
    check(third >= 2 and all(r & b for r in red for b in blue), "invalid triple assembly")
    kernel = frozenset({subset(0, 1, third)} |
                       {e | {0} for e in red} | {e | {1} for e in blue})
    check(len(kernel) == 1 + len(red) + len(blue), "repeated assembled triple")
    return kernel


def renamed(kernel, old, new):
    check(len(old) == len(new) and len(set(new)) == len(new) and len(set(old)) == len(old),
          "invalid relabelling")
    mapping = dict(zip(old, new))
    return tuple(sorted(tuple(sorted(mapping[v] for v in e)) for e in kernel))


def canonical(kernel):
    old = sorted(frozenset.union(*kernel))
    check(3 <= len(old) <= 7, "surviving support exceeds seven")
    return min(renamed(kernel, old, order) for order in permutations(range(len(old))))


def generate_templates():
    representatives = {}
    seen = set()
    for red, blue in graph_pairs():
        used = frozenset.union(*(red | blue))
        for third in sorted(used | {max(used) + 1}):
            k = make_kernel(red, blue, third)
            if k in seen:
                continue
            seen.add(k)
            data = classify(k)
            if data is None:
                continue
            rep = canonical(k)
            check(rep not in representatives or representatives[rep] == data,
                  "invariants changed upon relabelling")
            representatives[rep] = data
    return representatives


def labelled_copy(representatives):
    copies = set()
    root = subset(0, 1, 2)
    for rep in representatives:
        k = frozenset(map(frozenset, rep))
        old = sorted(frozenset.union(*k))
        for image in permutations(range(7), len(old)):
            check(len(old) == len(image) == len(set(image))
                  and all(0 <= v < 7 for v in image), "invalid partial permutation")
            mapping = dict(zip(old, image))
            # The ordered root is fixed only in the independent labelled census.
            original = {v for v in old if mapping[v] in root}
            pair = {v for v in old if mapping[v] in (0, 1)}
            if (frozenset(original) not in k or len(pair) != 2 or
                    not all(t & pair for t in k) or sum(pair <= t for t in k) != 1):
                continue
            copies.add(renamed(k, old, image))
    return copies


def direct_seven_board():
    pairs = small_subsets(range(2, 7), 2)
    check(len(pairs) == len(set(pairs)) == 10, "incomplete five-vertex board")
    labelled = set()
    count = 0
    for size in range(1, 11):
        for red_seq in combinations(pairs, size):
            red = frozenset(red_seq)
            eligible = tuple(e for e in pairs if all(e & f for f in red))
            for n in range(1, len(eligible) + 1):
                for blue_seq in combinations(eligible, n):
                    count += 1
                    k = make_kernel(red, frozenset(blue_seq), 2)
                    if classify(k) is not None:
                        labelled.add(tuple(sorted(tuple(sorted(e)) for e in k)))
    check(count == 4165, "incomplete labelled cross-graph enumeration")
    return labelled


def main():
    reps = generate_templates()
    check(labelled_copy(reps) == direct_seven_board(), "independent enumeration disagrees")
    counts = Counter(reps.values())
    expected = {
        (3, 5, 7, 3): 1, (3, 6, 6, 3): 1, (4, 5, 6, 3): 1, (4, 6, 4, 3): 1,
        (4, 7, 3, 3): 1, (5, 5, 5, 5): 1, (5, 6, 2, 1): 1, (5, 6, 2, 2): 1,
        (5, 6, 3, 3): 1, (6, 6, 1, 1): 1, (6, 6, 2, 2): 1, (7, 6, 1, 1): 3,
    }
    check(counts == expected, "census table changed")
    for (k, labels, h, spanned), number in sorted(counts.items()):
        print(k, labels, h, spanned, number)
        if k <= 4:
            check(k - spanned <= (1 if k == 4 else 0), "unexpected sparse kernel")
        elif h == 1:
            check(labels <= 6, "single two-cover outside the six-point argument")
        else:
            check(labels <= 6, "multiple two-covers outside the six-point argument")
            check(k - spanned <= 7, "period-seven extension has excessive slope")
            for delta in range(75, 82):
                light = 2 * (10 - k) + 4 * h
                heavy = 6 * spanned + (k - spanned) * (delta // 7)
                check(light + heavy <= delta, "trace count misses the star")
    print(len(reps), "isomorphism classes; 4165 independent labelled graph pairs tested.")


if __name__ == "__main__":
    main()
