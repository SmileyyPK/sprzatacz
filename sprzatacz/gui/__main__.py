"""python -m sprzatacz.gui [folder] — otwiera okno aplikacji."""

import sys
from pathlib import Path

from . import run

run(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
