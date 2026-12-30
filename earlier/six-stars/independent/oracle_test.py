"""Check Gray-code output against literal reconstruction of every tiny corner."""
import itertools
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path


def direct(case):
    n = len(case["c"])
    pairs = []
    for bits in range(1 << n):
        vector = case["v0"][:]
        credit = case["a"]
        for k in range(n):
            s = 2 * ((bits >> k) % 2) - 1
            credit += s * case["c"][k]
            for j, w in enumerate(case["u"][k]):
                vector[j] += s * w
        pairs.append((sum(x**2 for x in vector) - credit**2, -bits))
    score, neg_mask = max(pairs)
    return dict(id=case["id"], best=score, bits=-neg_mask, vertices=1 << n)


def tests():
    # All 729 ternary choices of bias, two 1D page values and credit terms.
    for a, x, y, z, c1, c2 in itertools.product(range(-1, 2), repeat=6):
        yield dict(a=a, v0=[x], c=[c1, c2], u=[[y], [z]])
    rng = random.Random(121603)
    for n in (1, 2, 3, 4, 7, 8):
        for d in (1, 7, 64):
            for lim in (1, 7, 2**70):
                def vec(dim):
                    return [rng.randint(-lim, lim) for _ in range(dim)]
                yield dict(a=vec(1)[0], v0=vec(d), c=vec(n), u=[vec(d) for _ in range(n)])


def run():
    cases = [dict(id=str(i), **c) for i, c in enumerate(tests())]
    want = [direct(c) for c in cases]
    # Largest permitted input. All signs positive uniquely maximize the first
    # residual axis because v0 contributes +1. Remaining 63 axes vanish.
    cases.append(dict(id="boundary", v0=[1] + 63*[0], u=[[1] + 63*[0]]*16, c=16*[0], a=17))
    want.append(dict(id="boundary", best=0, bits=65535, vertices=65536))
    cases.append(dict(id="dense", v0=64*[0], u=[64*[1]]*16, c=16*[0], a=129))
    want.append(dict(id="dense", best=64*16*16-129**2, bits=0, vertices=65536))
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "input.jsonl"
        cmd = [sys.executable, "-IBS", str(Path(__file__).with_name("oracle.py")), str(src)]
        src.write_text("".join(json.dumps(c) + "\n" for c in cases))
        actual = [json.loads(x) for x in subprocess.check_output(cmd).splitlines()]
        if actual != want:
            raise ArithmeticError("oracle disagreed with reconstruction")
        bad = ["", '{"id":"a","id":"b","a":1,"v0":[1],"u":[[0]],"c":[1]}']
        bad.extend(json.dumps(cases[0] | x) for x in [
            {"a":True}, {"u":[[1.0],[2]]}, {"c":[]}, {"v0":[0]*65},
            {"u":[[1]]*17,"c":[1]*17}, {"u":[[],[0]]}])
        for raw in bad:
            src.write_text(raw)
            res = subprocess.run(cmd, capture_output=True)
            if res.returncode == 0 or res.stdout:
                raise ValueError("invalid input accepted")
    print(f"{len(actual)-2} literal cross-checks, 2 analytic 16-sign controls, "
          f"{len(bad)} invalid-input checks passed. "
          f"{sum(row['vertices'] for row in actual)} vertices.")


if __name__ == "__main__":
    run()
