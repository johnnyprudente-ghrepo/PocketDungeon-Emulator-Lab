#!/usr/bin/env python3
"""Unmodified C actor suite, executed against exact D ROM in diagnostic mode."""
from pathlib import Path
import sys,hashlib,json
P=Path(__file__).resolve().parents[1];ROOT=P.parent
pin=json.loads((ROOT/'phase80d/frozen-c-identities.json').read_text())
source=ROOT/'phase80c/tests/phase80c_actors.py'
assert hashlib.sha256(source.read_bytes()).hexdigest()==pin[str(source.relative_to(ROOT))]
sys.path.insert(0,str(source.parent))
import phase80c_actors as m
m.ROM=P/'roms/PocketDungeon-Test014-D.gbc'
raise SystemExit(m.main())
