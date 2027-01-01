"""Generate temporary variants without writing to frozen source directories."""

from pathlib import Path
import subprocess

B = Path("foundation/direct")
E = Path("foundation/gap")
V = Path("work/gap")
V.mkdir(exist_ok=True, parents=True)


def compile(src, path, *opts):
    subprocess.run(
        [
            "clang++",
            "-O3",
            "-std=c++17",
            "-I" + str(V),
            "-I" + str(E),
            "-I" + str(B),
            str(src),
            *opts,
            "-o",
            str(path),
        ],
        check=True,
    )


def patch(src, *pairs):
    for old, new in pairs:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    return src


header = patch(
    (B / "direct.h").read_text(),
    ("x[192]", "x[256]"),
    ("n<192", "n<256"),
    ("struct Node{", '#include "links.h"\nstruct Node{'),
    ("auto r=features(a,b,m,level);", "auto r=observed(a,b,m,level);"),
)
(V / "direct.h").write_text(header)
source = patch(
    (B / "train.cpp").read_text(),
    (
        "int main(int argc,char **argv){",
        """#include <fstream>
#ifdef __APPLE__
#include <pthread/qos.h>
#endif
int main(int argc,char **argv){
#ifdef __APPLE__
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
#endif""",
    ),
    (
        "int before=rows.size();",
        """int before=rows.size();
  if(level==5){
   int x,y,margin;cin>>x>>y>>margin;
   U l=land(a|b);
   rows.push_back(contrast(observed(a,b,l&col(x),4),observed(a,b,l&col(y),4),margin));
  }""",
    ),
    (
        "rows.push_back(features(a,b,m,level));",
        "if(level!=5)rows.push_back(observed(a,b,m,level));",
    ),
    (
        "assert(int(rows.size())>=before+2);",
        """if(level==5){
   assert(int(residual.size())==before+2);
   residual[before]=residual.back()-residual[before];residual.pop_back();
  }else assert(int(rows.size())>=before+2);""",
    ),
    (
        "for(int j=0;j<7;j++){",
        """for(int k=0;k<(level==5?2:7);k++){
   int j=k; if(level==5)cin>>j;""",
    ),
    ("rng()%100>=62", "rng()%100>=36"),
    ("3000.", "1400."),
    ("?.24:.135", "?.24:.085"),
    ("minimum=12", "minimum=10"),
)
(V / "grow.cpp").write_text(source)
compile(V / "grow.cpp", V / "grow")
(V / "policy.cpp").write_text(
    (B / "play.cpp").read_text() + "\n" + (E / "pair.cpp").read_text()
)
compile(V / "policy.cpp", V / "policy.lib", "-shared", "-fPIC")
