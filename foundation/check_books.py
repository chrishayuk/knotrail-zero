"""Execute notebook cells offline with Python's standard library and the built example."""

from pathlib import Path
import json

for book in sorted(Path("foundation").glob("*.ipynb")):
    ns = {"__name__": "__main__"}
    for cell in json.loads(book.read_text())["cells"]:
        if cell["cell_type"] == "code":
            exec(compile("".join(cell["source"]), str(book), "exec"), ns)
    print(book, "passed")
