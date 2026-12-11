"""python -m sprzatacz.gui [folder] — otwiera okno aplikacji."""

import sys
from pathlib import Path

from . import apply_hub_args, run

hub = apply_hub_args(sys.argv[1:])  # SmileyyHub: --settings, --language en|pl
run(Path(hub.rest[0]) if hub.rest else None, open_settings=hub.settings)
