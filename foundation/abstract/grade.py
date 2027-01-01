from archive import *
import assess

assess.R = here / "results"
from pathlib import Path

ps = read("roots")
for h in range(6):
    assert len(read(f"actions{h}")) == len(ps)
assess.score([p for p in ps], "abstract_grades")
