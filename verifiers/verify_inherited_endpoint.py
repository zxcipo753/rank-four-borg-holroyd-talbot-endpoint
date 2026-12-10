"""Supplementary integer checks for the inherited unspanned and small-host reductions."""
import json
from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations, product
from lzma import decompress
from math import comb
from pathlib import Path


def check(condition, description):
    if not condition:
        raise RuntimeError(description)


def subsets(points, rank):
    return {frozenset(q) for q in combinations(sorted(points), rank)}


def orbit(triples):
    reps = set()
    for order in permutations(range(7)):
        renaming = dict(zip(range(7), order))
        reps.add(tuple(sorted(sum(1 << renaming[i] for i in t) for t in triples)))
    return reps


def unspanned():
    # Completeness of these 604 orbits is independently verified by the local
    # inherited-traces reader. Classify them directly using ordinary subsets.
    data = json.loads(decompress((Path(__file__).with_name('inherited_trace_certificates.json.xz')).read_bytes()))
    check(isinstance(data, dict) and 'seven' in data and len(data['seven']) == 2, 'missing seven-label input')
    half, _ = data['seven']
    codes = []
    for record in half:
        check(isinstance(record, list) and len(record) == 5, 'malformed game record')
        code, *_ = record
        check(type(code) is int and 0 <= code < 1 << 35, 'invalid game code')
        codes.append(code)
    check(len(codes) == len(set(codes)) == 604, 'incorrect game list')
    table = {mask: frozenset(i for i in range(7) if (mask >> i) & 1) for mask in range(128)}
    triples = tuple(t for mask, t in sorted(table.items()) if len(t) == 3)
    pairs = subsets(range(7), 2)
    found = set()
    nclasses = 0
    for code in codes:
        family = frozenset(t for j, t in enumerate(triples) if (code >> j) & 1)
        covers = {p for p in pairs if all(p & s for s in family)}
        if family and covers and not any(p <= t for p in covers for t in family):
            copies = orbit(family)
            check(not (found & copies), 'unspanned orbits overlap')
            found.update(copies)
            nclasses += 1
    models = ((7, 11, 21, 25, 44, 50), (7, 25, 42, 52))
    expected = set()
    for model, cover_masks in zip(models, ((33,), (12, 18, 33))):
        check(len(set(model)) == len(model) and all(s in table for s in model + cover_masks), 'model label error')
        family = frozenset(table[s] for s in model)
        covers = {p for p in pairs if all(p & t for t in family)}
        check(covers == {table[s] for s in cover_masks}, 'incorrect model two-covers')
        expected.update(orbit(family))
    check(nclasses == 2 and found == expected and len(found) == 840, 'unspanned classification')
    pasch = {table[m] for m in (7, 25, 42, 52)}
    partition = {table[m] for m in (12, 18, 33)}
    old = frozenset(range(6))
    transversals = {t for t in subsets(old, 3) if all(len(t & p) == 1 for p in partition)}
    check(transversals == pasch | {old - t for t in pasch}, 'Pasch product orientations')
    conflicts = {frozenset((t, old - t)) for t in subsets(old, 3) - transversals}
    incidence = Counter()
    for halves in conflicts:
        a, b = halves
        used = frozenset(p for p in partition if len(a & p) != 1)
        check(len(used) == 2 and all(len(a & p) + len(b & p) == 2 for p in used), 'Pasch conflict shape')
        incidence[used] += 1
    check(len(incidence) == 3 and set(incidence.values()) == {2}, 'Pasch conflict multiplicities')


def weighted_trace(k):
    m = 8 - k
    patterns = [a for a in range(1, 1 << k) if bin(a).count('1') <= 3]
    values, compatible = {}, {}
    for j, pattern in enumerate(patterns):
        bit = 1 << j
        needed = 4 - bin(pattern).count('1')
        values[bit] = comb(m, needed) if 0 <= needed <= m else 0
        compatible[bit] = sum(1 << q for q, other in enumerate(patterns) if pattern & other)

    @lru_cache(None)
    def search(pool):
        if not pool:
            return 0
        first = pool & -pool
        check(first in values and first in compatible, 'unknown weighted trace')
        rest = pool ^ first
        return max(search(rest), values[first] + search(rest & compatible[first]))

    return search((1 << len(patterns)) - 1)


def host_counts():
    totals = set()
    for k in range(1, 6):
        shared = tuple(range(k))
        left = tuple(range(k, 8))
        right = tuple(range(8, 16 - k))
        first = frozenset(shared + left)
        second = frozenset(shared + right)
        pair = subsets(first - {0}, 3) | subsets(second - {0}, 3)
        check(len(pair) + 15 >= 75, 'new point in a third host')
        for core in range(1, k + 1):
            for l in range(len(left) + 1):
                r = 8 - core - l
                if 0 <= r <= len(right):
                    third = frozenset(shared[:core] + left[:l] + right[:r])
                    if third not in (first, second):
                        totals.add(len(pair | subsets(third - {0}, 3)))
    check(min(totals) == 75 and (weighted_trace(4), weighted_trace(5)) == (34, 31), 'small-host extrema')
    blocks = {i: frozenset(range(4 * i, 4 * i + 4)) for i in range(3)}
    coverage = Counter()

    def add(parts, mass):
        check(len(parts) == len(set(parts)) == 3 and all(len(a) == 4 for a in parts)
              and len(frozenset.union(*parts)) == 12, 'invalid disjoint four-partition')
        coverage.update({a: mass for a in parts})

    add(tuple(blocks.values()), 12)
    for step in (-1, 1):
        for choice in product(*blocks.values()):
            tips = dict(enumerate(choice))
            add(tuple((q - {tips[i]}) | {tips[(i + step) % 3]} for i, q in blocks.items()), 3)
    for choice in product(*(subsets(q, 2) for q in blocks.values())):
        portions = dict(enumerate(choice))
        add(tuple(portions[i] | (blocks[(i + 1) % 3] - portions[(i + 1) % 3]) for i in blocks), 2)
    check(len(coverage) == 207 and set(coverage.values()) == {12} and 207 // 3 == 69, 'three-host partition')


if __name__ == '__main__':
    unspanned()
    host_counts()
    print('Both unspanned orbits (840 labelled systems), the Pasch conflicts, and the small-host bounds 75, 34, 31 and 69 verified.')
