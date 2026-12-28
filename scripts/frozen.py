"""Find a frozen file by its digest. Later studies extend some sources and
archive the earlier version under results/<study>/previous."""
from hashlib import sha256
from pathlib import Path

def matches(path, digest):
    return path.is_file() and sha256(path.read_bytes()).hexdigest() == digest

def check(manifest):
    """Every file of the manifest exists as it was, in place or archived.
    Only sources may be archived: a changed result is always an error."""
    archive = [p for p in Path("results").glob("*/previous/**/*") if p.is_file()]
    for line in Path(manifest).read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        path = Path(name)
        if matches(path, digest):
            continue
        assert path.suffix == ".rs", f"{name} has changed"
        found = any(matches(p, digest) for p in archive if p.name == path.name)
        assert found, f"{name} has changed and no archive holds it"
