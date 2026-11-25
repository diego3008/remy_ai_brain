import sys
from pathlib import Path

# scripts/ is not a package; make check_docs importable from every test file.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
