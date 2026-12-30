"""Replay the native V72.15 CPU referee with the five Mission 8 mask extracts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import shutil
import subprocess
import sys
import json

def main():
    here = Path(__file__).resolve().parents[1]
    source = here / "native" / "v72.15"
    math = "math_v72_15"
    receipt = "v72_15_cpu_referee_receipt.json"
    expected = json.loads((source / math / receipt).read_bytes())
    cu = source / "gpu_v72_15" / "lantern_v72_15_d128_gpu.cu"
    with TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(source, work)
        script = work / math / "verify_v72_15_cpu.py"
        original = script.read_text()
        start = original.index("ROOT = pathlib.Path(")
        end = original.index("LEAN_DIR = ROOT", start)
        script.write_text(original[:start] +
            'ROOT = pathlib.Path(__file__).resolve().parents[1]\n'
            'M8_UNPACKED = ROOT / "masks"\n' + original[end:])
        result = work / math / receipt
        result.unlink()
        subprocess.run([sys.executable,"-IBS",str(script)],cwd=work,check=True)
        actual = json.loads(result.read_bytes())
        if actual != expected:
            raise ValueError("Different receipt fields: " +
                str([k for k in set(actual)|set(expected) if actual.get(k)!=expected.get(k)]))
        digest = hashlib.sha256(cu.read_bytes()).hexdigest()
        if digest not in json.dumps(expected):
            raise ValueError("CUDA source file differs from archived digest")
    print("PASS V72.15 CPU replay and CUDA source digest. No GPU run.")

if __name__ == "__main__":
    main()
