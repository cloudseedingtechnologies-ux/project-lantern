"""Rebuild RC1 reference cases and cross-check the public result registers."""
from pathlib import Path
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root.parents[2] / 'tools'))
    from auditor_cli import main
    main(root, rc1=True)
