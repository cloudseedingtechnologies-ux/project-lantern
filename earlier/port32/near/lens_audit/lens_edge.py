"""A reproducible pair of legal streams for Lens32 protocol 1."""

FACTORS = (
    1, 2, 3, 5, 7, 4, 11, 9, 13, 1, 8, 12, 10, 6, 2, 3, 5, 7,
    1, 4, 3, 9, 6, 2, 8, 4, 5, 1, 11, 7, 3, 13, 5, 2, 1, 8, 10, 11, 9, 2, 3,
)
CORRECTIONS = {
    18: (143, 45, -2), 19: (39, 37, -1), 21: (63, 28, -1), 22: (25, 24, -1),
    24: (35, 26, -1), 26: (39, 30, 1), 28: (96, 17, -1), 29: (2, 0, -1),
    30: (17, 3, 1), 31: (77, 76, 1), 33: (64, 62, 1), 34: (31, 5, 1),
    35: (31, 27, 1), 37: (43, 35, 1), 38: (5, 0, 1), 39: (22, 7, -1),
    40: (2, 0, 1),
}


def witness(case):
    """Return the 2,048 rows. Case 0 is infeasible and case 1 is feasible."""
    if case not in (0, 1):
        raise ValueError("expected case 0 or 1")
    co = [0] * 256
    other = [0] * 256
    poly = [1]
    corrections = dict(CORRECTIONS)
    corrections[41] = (2 - case, 0, -1)
    for j, f in enumerate(FACTORS, 1):
        poly = [x - y for x, y in zip([0] * f + poly, poly + [0] * f)]
        if j == 18:
            for i, v in enumerate(poly):
                co[54 + i] = 103 * v
        if j == 36:
            other[:len(poly)] = poly
        if j in corrections:
            a, b, mult = corrections[j]
            for i, v in enumerate(poly):
                co[a + i] += mult * v
                co[b + i] -= mult * v
    if max(map(abs, co + other)) > 1024:
        raise ArithmeticError("coefficient outside allowed range")
    rows = []
    for k, (main, side) in enumerate(zip(co, other), -128):
        a, r = divmod(main, 8)
        b, s = divmod(side, 8)
        for i in range(8):
            tiny = b + (i < s)
            rows.append((k, a + (i < r), tiny, tiny, tiny))
    return rows


def _require(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def certify(rows, case):
    """Certify feasibility with an extra offline enclosure at F=200."""
    from fixture import row_weights
    keys, *cols = zip(*rows)
    weights = row_weights(keys, 1, True)
    mass = sum(weights)
    centers = tuple((sum(v * wt for v, wt in zip(col, weights)) << 326) // mass
                    for col in cols)
    unit = 1 << 200
    main, *side = centers
    _require(unit // 2 < main - 2 < main + 2 < unit, "wrong leading interval")
    _require(max(map(abs, side)) + 2 < unit // 2, "wrong side intervals")
    side_max = sum((abs(a) + 2) ** 2 for a in side)
    if case == 0:
        slack = 100 * (unit - main - 2) ** 2 - (main + 2) ** 2 - side_max
        _require(slack > 0, "strict infeasibility bound failed")
    else:
        slack = (main - 2) ** 2 - 100 * ((unit - main + 2) ** 2 + side_max)
        _require(slack >= 0, "inclusive feasibility bound failed")
    return centers, 11 * main - 10 * unit, slack


def run():
    import hashlib
    import os
    import sys
    import lens_ref
    from fixture import ROM, pack, raw
    print("Python", sys.version.split()[0], "platform", sys.platform,
          "affinity", sorted(os.sched_getaffinity(0)), "nice", os.nice(0))
    lens_ref.verify_rom(ROM)
    previous = None
    for case in (0, 1):
        rows = witness(case)
        source, buf = raw(rows), pack(rows)
        boxes = lens_ref.layout(source, buf, ROM)
        _require(buf[:3] == bytes([2, 22, 0]), "unexpected packet geometry")
        _require([q for q in boxes if boxes[q][1] == 170] == [-1, 1],
                 "unexpected mark set")
        _require(lens_ref.vote(*boxes[1]) == ((1, 0, 0, 0), "HOLD"),
                 "unexpected boundary classification")
        _require(all(lens_ref.vote(*box)[1] == "YES" for q, box in boxes.items() if q != 1),
                 "another query did not pass")
        if previous is not None:
            _require(previous == buf, "packets differ")
        previous = buf
        centers, gap, slack = certify(rows, case)
        print("case", case, "raw sha256", hashlib.sha256(source).hexdigest())
        print("packet sha256", hashlib.sha256(buf).hexdigest())
        print("q=1 Lens32 box", boxes[1])
        print("F=200 centers", centers)
        print("11 c0 - 10 unit", gap, "certificate slack", slack)
        print("offline q=1", "YES" if case else "IMPOSSIBLE", "other 31 YES")
    print("Identical 15872-byte packets verified")


if __name__ == "__main__":
    run()
