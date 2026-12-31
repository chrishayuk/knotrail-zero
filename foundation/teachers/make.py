"""Compile original heuristic with optional independent perturbations, no assessment data."""

from pathlib import Path
import subprocess

b = Path("foundation/direct")
w = Path("work/teachers")
w.mkdir(exist_ok=True, parents=True)
s = (b / "teach.cpp").read_text().split("int main(")[0]
s = (
    s.replace(
        "int search(",
        """
static U salt=0;
static int noise(U a,U b){
 if(!salt)return 0;
 U x=hashkey(a,b)^salt;
 x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
 x=(x^(x>>27))*0x94d049bb133111ebULL;
 return int((x^(x>>31))%49)-24;
}
int search(""",
    )
    .replace("clamp(evaluate", "clamp(noise(a,b)+evaluate")
    .replace("U hash=2*a+b;", "U hash=(2*a+b)^salt;")
)
(w / "oracle.cpp").write_text(s + Path("foundation/teachers/queries.h").read_text())
subprocess.run(
    [
        "clang++",
        "-O3",
        "-std=c++17",
        "-I" + str(b),
        str(w / "oracle.cpp"),
        "-o",
        str(w / "search"),
    ],
    check=True,
)
