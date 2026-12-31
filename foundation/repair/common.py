"""Scratch namespace for the isolated repair study."""

from pathlib import Path
import sys

sys.path.insert(0, "foundation/night")
from qualification import load as load, write as write, digest as digest

out = Path("work/repair2")
archive = Path("foundation/night/results")
here = Path("foundation/repair/results")
