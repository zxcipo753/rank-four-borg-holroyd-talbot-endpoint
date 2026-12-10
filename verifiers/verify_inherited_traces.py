"""Reconstruct the archived six-/seven-label rank-four duals from data literals."""
import argparse
import ast
import json
from base64 import b85decode
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, permutations, product
from lzma import decompress
from math import factorial, gcd
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE / 'inherited_trace_certificates.json.xz'
BASE = 1 << 16


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def pop(mask):
    return bin(mask).count('1')


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def literal(archive_dir, filename, name):
    tree = ast.parse((archive_dir / filename).read_text(encoding='utf-8'))
    matches = [node.value for node in tree.body if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    check(len(matches) == 1, 'missing or repeated certificate declaration')
    expression, = matches
    if name == 'CERTIFICATES':
        # A duplicate literal dictionary key would otherwise be silently lost.
        for node in ast.walk(expression):
            if isinstance(node, ast.Dict):
                keys = [ast.literal_eval(k) for k in node.keys]
                check(len(keys) == len(set(keys)), 'duplicate certificate dictionary key')
    return ast.literal_eval(expression)


def packed(archive_dir, filename):
    data = literal(archive_dir, filename, 'PACKED')
    check(isinstance(data, bytes), 'packed archive must be a bytes literal')
    return json.loads(decompress(b85decode(b''.join(data.split()))))


def archive_payload(archive_dir):
    six_data = literal(archive_dir, 'verify_six_core.py', 'CERTIFICATES')
    check(set(six_data) == {8, 9}, 'archived six-label thresholds')
    six_halves = [[[list(rep), [list(entry) for entry in cases[rep]]] for rep in sorted(cases)]
                  for cases in (six_data[8], six_data[9])]
    return {'format': 1, 'six': six_halves, 'seven': packed(archive_dir, 'verify_seven_core.py'),
            'conflicts': packed(archive_dir, 'verify_triple_kernels.py')}


def local_payload(archive_dir=None):
    raw = decompress(DATA.read_bytes())
    stored = json.loads(raw)
    check(isinstance(stored, dict) and set(stored) == {'format', 'six', 'seven', 'conflicts'}
          and stored['format'] == 1, 'invalid local certificate container')
    if archive_dir is not None:
        source = archive_payload(archive_dir)
        check(stored == source, 'local records differ from the three archived literal collections')
        reference = json.dumps(source, separators=(',', ':'), ensure_ascii=True).encode('ascii')
        check(raw == reference, 'uncompressed local certificate bytes differ from canonical archive data')
        print('The local data match all three archived certificate collections, including the canonical JSON bytes.')
    return stored


class Board:
    def __init__(self, n):
        self.n = n
        self.full = (1 << n) - 1
        self.ranks = {s: pop(s) for s in range(self.full + 1)}
        self.triples = tuple(s for s, rank in self.ranks.items() if rank == 3)
        self.states = tuple(s for s, rank in self.ranks.items() if rank <= 4)
        self.code_bit = {s: 1 << i for i, s in enumerate(self.triples)}
        self.maps = []
        self.code_maps = []
        self.by_order = {}
        for order in permutations(range(n)):
            mapping = dict(zip((1 << i for i in range(n)), (1 << j for j in order)))
            perm = {s: sum(mapping[b] for b in bits(s)) for s in self.ranks}
            self.maps.append(perm)
            self.by_order[order] = perm
            self.code_maps.append({s: self.code_bit[perm[s]] for s in self.triples})

    def decode(self, code):
        check(type(code) is int and 0 <= code < (1 << len(self.triples)), 'invalid game bit code')
        return frozenset(t for t, bit in self.code_bit.items() if code & bit)

    def orbit(self, chosen):
        check(chosen <= self.code_bit.keys(), 'game contains an invalid triple')
        code = sum(self.code_bit[t] for t in chosen)
        images = set()
        stabilizer = []
        for p, action in zip(self.maps, self.code_maps):
            value = sum(action[t] for t in chosen)
            images.add(value)
            if value == code:
                stabilizer.append(p)
        check(len(images) * len(stabilizer) == len(self.maps), 'orbit/stabilizer identity')
        columns = sorted({tuple(sorted({p[s] for p in stabilizer})) for s in self.states})
        flattened = [s for col in columns for s in col]
        check(len(flattened) == len(set(flattened)) == len(self.states), 'columns do not partition all states')
        return images, columns

    def profile(self, chosen):
        # Canonicalise with vertex degrees ordered first. A stabilising map
        # permutes only labels of equal degree, so most games require few maps.
        degree = {v: sum(bool(s & (1 << v)) for s in chosen) for v in range(self.n)}
        groups = [tuple(v for v in range(self.n) if degree[v] == d) for d in sorted(set(degree.values()))]
        base_order = {v: i for i, v in enumerate(v for g in groups for v in g)}
        base_key = tuple(base_order[v] for v in range(self.n))
        check(base_key in self.by_order, 'invalid degree ordering')
        base = self.by_order[base_key]
        canonical_bit = {s: self.code_bit[base[s]] for s in self.triples}
        stabilizer = []
        key = None
        for reordered in product(*(permutations(g) for g in groups)):
            images = {v: w for g, gs in zip(groups, reordered) for v, w in zip(g, gs)}
            order = tuple(images[v] for v in range(self.n))
            check(order in self.by_order, 'invalid degree-preserving permutation')
            p = self.by_order[order]
            vals = tuple(p[t] for t in chosen)
            code = sum(canonical_bit[t] for t in vals)
            if key is None or key > code:
                key = code
            if all(t in chosen for t in vals):
                stabilizer.append(p)
        check(key is not None and stabilizer and factorial(self.n) % len(stabilizer) == 0, 'invalid stabilizer')
        columns = sorted({tuple(sorted({p[s] for p in stabilizer})) for s in self.states})
        flat = [s for col in columns for s in col]
        check(len(flat) == len(set(flat)) == len(self.states), 'incomplete state orbit partition')
        return key, factorial(self.n) // len(stabilizer), columns

    def projections(self, columns):
        # One signed radix digit per orbit, most significant orbit first. The
        # exchange multipliers per projected count are bounded by 9+5+7; no
        # projected count exceeds 128. Differences are therefore < BASE/2.
        check((9 + 5 + self.n) * (self.full + 1) < BASE // 2, 'insufficient signed-radix width')
        units = {s: BASE ** j for j, col in enumerate(reversed(columns)) for s in col}
        projected = []
        for board in range(1, self.full + 1):
            traces = defaultdict(int)
            for state, unit in units.items():
                traces[board & state] += unit
            projected.append((board, dict(traces)))
        stars = sorted({sum(unit for s, unit in units.items() if s & bit)
                        for bit in bits(self.full)})
        return projected, stars

    def exchanges(self, mu, projected, named):
        rows = set()
        for board, traces in projected:
            for face, count in traces.items():
                rank = self.ranks[face]
                free = mu - 4 - self.ranks[board] + rank
                if not face or (free <= 0 and not named):
                    continue
                complement = board ^ face
                for point in bits(face):
                    predecessor = face ^ point
                    base = free * count - (5 - rank) * traces[predecessor]
                    if free > 0:
                        rows.add(base)
                    if named:
                        selected = complement
                        while selected:
                            if free + self.ranks[selected] > 0:
                                rows.add(base + self.ranks[selected] * count - sum(
                                    traces[predecessor | other] for other in bits(selected)))
                            selected = (selected - 1) & complement
        return sorted(rows)


def digits(code, length):
    letters = []
    for _ in range(length):
        code, value = divmod(code, BASE)
        if value >= BASE // 2:
            code += 1
            value -= BASE
        letters.append(value)
    check(code == 0, 'packed coefficient length mismatch')
    return tuple(reversed(letters))


def dual(board, chosen, columns, projected, stars, mu, named, multipliers, target, conflict=False):
    source = board.exchanges(mu, projected, named)
    packed_rows = source + stars
    ncols = len(columns)
    score = []
    bad = []
    for i, col in enumerate(columns):
        selected = {s in chosen or (board.ranks[s] == 4 and (board.n == 6 or board.full ^ s not in chosen))
                    for s in col}
        check(len(selected) == 1, 'objective varies on an orbit')
        is_bad = {s in chosen and any(not (s & t) for t in chosen) for s in col}
        check(len(is_bad) == 1, 'conflict predicate varies on an orbit')
        if conflict and is_bad == {True}:
            bad.append((i, len(col)))
            score.append(0)
        else:
            score.append(len(col) * int(selected == {True}))
    score.extend(length for _, length in bad)
    limits = [0] * len(source) + [1] * len(stars)
    extras = {}
    for extra, (ordinary, _) in enumerate(bad):
        check(0 <= ordinary < ncols and 0 <= extra < len(bad), 'invalid conflict orbit')
        for cost in (0, 1):
            idx = len(limits)
            entries = {ncols + extra: 35} if cost else {ordinary: -1, ncols + extra: 1}
            extras[idx] = tuple(entries.get(j, 0) for j in range(len(score)))
            limits.append(cost)
    check(all(type(j) is int and 0 <= j < len(limits) for j, _ in multipliers), 'multiplier index out of bounds')
    check(len(set(j for j, _ in multipliers)) == len(multipliers), 'repeated multiplier row')
    check(all(w >= 0 for _, w in multipliers), 'negative dual weight')
    scale = 1
    for _, weight in multipliers:
        scale = (scale // gcd(scale, weight.denominator)) * weight.denominator
    total = [0] * len(score)
    price = 0
    for j, weight in multipliers:
        w = weight.numerator * (scale // weight.denominator)
        price += w * limits[j]
        if j in extras:
            row = extras[j]
        else:
            check(0 <= j < len(packed_rows), 'packed row index out of bounds')
            row = digits(packed_rows[j], ncols) + (0,) * len(bad)
        check(len(row) == len(total), 'dual row has wrong width')
        total = [a + w * b for a, b in zip(total, row)]
    check(price * target.denominator == scale * target.numerator, 'incorrect dual star cost')
    check(all(a >= scale * b for a, b in zip(total, score)), 'dual fails to dominate a column')


def unpack_dual(den, indices, weights):
    check(type(den) is int and den > 0, 'invalid common denominator')
    check(len(indices) == len(weights) and all(type(w) is int and w >= 0 for w in weights),
          'invalid multiplier vectors')
    return [(j, Fraction(w, den)) for j, w in zip(indices, weights)]


def six(halves):
    check(len(halves) == 2, 'six-label thresholds')
    compiled = []
    for half in halves:
        table = {}
        for record in half:
            check(len(record) == 2, 'invalid six-label record')
            sequence, entries = record
            check(isinstance(sequence, list) and all(type(t) is int for t in sequence), 'invalid six-label game')
            key = tuple(sequence)
            check(key not in table, 'duplicated six-label representative')
            table[key] = entries
        compiled.append(table)
    eight, nine = compiled
    check(len(eight) == 13 and eight.keys() == nine.keys(), 'six-label representative mismatch')
    board = Board(6)
    seen = set()
    for seq in eight:
        chosen = frozenset(seq)
        check(len(seq) == len(chosen) == 10 and all(t in board.code_bit and board.full ^ t not in chosen for t in chosen),
              'six-label orientation is incomplete')
        images, columns = board.orbit(chosen)
        check(not (seen & images), 'six-label representative repeated')
        seen.update(images)
        proj, stars = board.projections(columns)
        for mu, raw, target in ((8, eight, Fraction(1)), (9, nine, Fraction(45, 56))):
            mult = []
            for j, num, den in raw[seq]:
                check(type(num) is int and type(den) is int and den > 0 and num >= 0, 'invalid rational multiplier')
                mult.append((j, Fraction(num, den)))
            dual(board, chosen, columns, proj, stars, mu, False, mult, target)
    check(len(seen) == 1024, 'six-label orientations not exhausted')
    print('All 26 six-label duals verified on 1,024 orientations.', flush=True)


def records(data, width):
    out = {}
    for record in data:
        check(len(record) == width, 'wrong certificate record width')
        code, *cells = record
        check(type(code) is int and code not in out, 'invalid or repeated game record')
        out[code] = cells
    return out


def independent_count(board):
    masks = {bit: sum(value for t, value in board.code_bit.items() if not t & s)
             for s, bit in board.code_bit.items()}

    @lru_cache(None)
    def visit(available):
        if not available:
            return 1
        bit = available & -available
        rest = available ^ bit
        return visit(rest) + visit(rest & ~masks[bit])

    return visit((1 << len(board.triples)) - 1)


def seven(halves, corner):
    board = Board(7)
    check(len(halves) == 2, 'wrong number of seven-label thresholds')
    eight, nine = (records(half, 5) for half in halves)
    check(len(eight) == 604 and eight.keys() == nine.keys(), 'seven-label representative mismatch')
    normal = set()
    total = 0
    kernels = {}
    named_count = 0
    pairs = tuple(s for s, r in board.ranks.items() if r == 2)
    for code in eight:
        chosen = board.decode(code)
        check(all(a & b for a, b in combinations(chosen, 2)), 'nonintersecting normal game')
        key, orbit_size, columns = board.profile(chosen)
        check(key not in normal, 'duplicate seven-label orbit')
        normal.add(key)
        total += orbit_size
        if not any(all(p & t for t in chosen) for p in pairs):
            kernels[key] = orbit_size
        proj, stars = board.projections(columns)
        for mu, raw, target in ((8, eight, Fraction(1)), (9, nine, Fraction(35 + len(chosen), 56))):
            named, den, indices, weights = raw[code]
            check(type(named) is int and named in {0, 1} and (not named or mu == 8), 'invalid named-exchange flag')
            named_count += named
            dual(board, chosen, columns, proj, stars, mu, bool(named), unpack_dual(den, indices, weights), target)
    check(total == independent_count(board) == 1278686 and named_count == 1, 'seven-label class census')
    check(len(kernels) == 25 and sum(kernels.values()) == 32615, 'covering-three kernel census')
    print('All 1,208 seven-label duals verified on 1,278,686 intersecting systems.', flush=True)

    check(len(corner) == 2, 'conflict data format')
    seeds, rows = corner
    conflict_records = records(rows, 4)
    check(len(seeds) == len(set(seeds)) == 25 and len(conflict_records) == 33, 'conflict input count')
    lookup = {}
    for code, (den, indices, weights) in conflict_records.items():
        chosen = board.decode(code)
        check(any(not (a & b) for a, b in combinations(chosen, 2)), 'conflict representative lacks conflict')
        images, columns = board.orbit(chosen)
        check(not any(image in lookup for image in images), 'duplicate conflict orbit')
        lookup.update(dict.fromkeys(images, code))
        proj, stars = board.projections(columns)
        dual(board, chosen, columns, proj, stars, 8, False, unpack_dual(den, indices, weights), Fraction(1), True)
    seen_seeds, found = set(), set()
    largest = 0
    for code in seeds:
        chosen = board.decode(code)
        key, _, _ = board.profile(chosen)
        check(key in kernels and key not in seen_seeds, 'invalid conflict source kernel')
        seen_seeds.add(key)
        admissible = {s for s in board.triples if all(s & t for t in chosen)}
        largest = max(largest, len(admissible))
        others = sorted(admissible - chosen)
        for k in range(len(others) + 1):
            for extra in combinations(others, k):
                if any(not (a & b) for a, b in combinations(extra, 2)):
                    new_code = code | sum(board.code_bit[t] for t in extra)
                    check(new_code in lookup, 'missing conflict class')
                    found.add(lookup[new_code])
    check(largest == 14 and found == conflict_records.keys(), 'unaccounted conflict cases')
    print('All 33 conflict duals verified; all extensions of 32,615 covering-three kernels accounted for.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare-archive-only', action='store_true',
                        help='compare the local data with the three original data literals and exit')
    parser.add_argument('--archive-dir', type=Path, metavar='PATH',
                        help='directory containing the three original Python certificate collections')
    args = parser.parse_args()
    if args.compare_archive_only != (args.archive_dir is not None):
        parser.error('use --compare-archive-only together with --archive-dir PATH')
    if args.archive_dir is not None:
        for name in ('verify_six_core.py', 'verify_seven_core.py', 'verify_triple_kernels.py'):
            if not (args.archive_dir / name).is_file():
                parser.error('archive directory is missing ' + name)
    data = local_payload(args.archive_dir)
    if not args.compare_archive_only:
        six(data['six'])
        seven(data['seven'], data['conflicts'])
