"""Build the persistent capability graph. All joins use seed and oriented board identity."""
from pathlib import Path
import sqlite3
import sys

out=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/capability")
path=Path(sys.argv[2]) if len(sys.argv)>2 else out/"capabilities.sqlite"
if path.exists():
    raise SystemExit(f"Refusing to overwrite {path}. Supply a new destination as argument 2." if len(sys.argv)<3 else "Destination exists")
db=sqlite3.connect(path)
db.executescript("""
PRAGMA foreign_keys=ON;
CREATE TABLE capability(seed INTEGER,group_no INTEGER,mine INTEGER,theirs INTEGER,refutation TEXT,
    PRIMARY KEY(seed,group_no),UNIQUE(seed,mine,theirs)) WITHOUT ROWID;
CREATE TABLE member(seed INTEGER,group_no INTEGER,slot INTEGER,mine INTEGER,theirs INTEGER,action INTEGER,
    PRIMARY KEY(seed,group_no,slot), FOREIGN KEY(seed,group_no) REFERENCES capability) WITHOUT ROWID;
CREATE INDEX by_decision ON member(seed,mine,theirs);
CREATE TABLE continuation(seed INTEGER,group_no INTEGER,mine INTEGER,theirs INTEGER,action INTEGER,reply INTEGER,
    next_mine INTEGER,next_theirs INTEGER, FOREIGN KEY(seed,group_no) REFERENCES capability);
CREATE INDEX by_source ON continuation(seed,group_no,mine,theirs);
CREATE TABLE term(seed INTEGER,term_no INTEGER,birth INTEGER,before REAL,after REAL,template TEXT,
    PRIMARY KEY(seed,term_no)) WITHOUT ROWID;
CREATE TABLE contrast(seed INTEGER,mine INTEGER,theirs INTEGER,target INTEGER,rival INTEGER,term_no INTEGER,sign INTEGER,
    PRIMARY KEY(seed,mine,theirs,term_no),FOREIGN KEY(seed,term_no) REFERENCES term) WITHOUT ROWID;
CREATE TABLE outcome(seed INTEGER,group_no INTEGER,method TEXT,members INTEGER,agreed INTEGER,guarantee TEXT,
    calls INTEGER,refutation TEXT,restricted TEXT, PRIMARY KEY(seed,group_no,method),
    FOREIGN KEY(seed,group_no) REFERENCES capability) WITHOUT ROWID;
CREATE TABLE intervention(seed INTEGER,term_no INTEGER,operation TEXT,group_no INTEGER,before TEXT,after TEXT,refutation TEXT,
    PRIMARY KEY(seed,term_no,operation,group_no),FOREIGN KEY(seed,term_no) REFERENCES term,
    FOREIGN KEY(seed,group_no) REFERENCES capability) WITHOUT ROWID;
CREATE TABLE proposal(seed INTEGER,step INTEGER,method TEXT,revision TEXT,terms INTEGER,PRIMARY KEY(seed,step,method)) WITHOUT ROWID;
CREATE TABLE publication(seed INTEGER,step INTEGER,gate TEXT,early TEXT,switch INTEGER,protected INTEGER,kept INTEGER,
    added INTEGER,score_x2 INTEGER,terms INTEGER,revision TEXT,PRIMARY KEY(seed,step,gate)) WITHOUT ROWID;
CREATE TABLE exam(panel TEXT,position INTEGER,mine INTEGER,theirs INTEGER,PRIMARY KEY(panel,position),UNIQUE(mine,theirs)) WITHOUT ROWID;
CREATE TABLE verified(seed INTEGER,step INTEGER,method TEXT,panel TEXT,position INTEGER,
    PRIMARY KEY(seed,step,method,panel,position),FOREIGN KEY(panel,position) REFERENCES exam) WITHOUT ROWID;
CREATE VIEW interference AS
    SELECT seed,term_no,operation,sum(after='F') AS broken,sum(after='W') AS restored
    FROM intervention GROUP BY seed,term_no,operation HAVING min(after)<>max(after);
CREATE VIEW overlap AS
    SELECT a.seed,a.group_no AS left_id,b.group_no AS right_id,a.operation,
        count(*) AS shared,sum(a.after<>b.after) AS opposing
    FROM intervention a JOIN intervention b USING(seed,term_no,operation)
    WHERE a.group_no<b.group_no GROUP BY a.seed,left_id,right_id,a.operation;
CREATE VIEW collateral AS SELECT * FROM outcome WHERE agreed=members AND guarantee='F' AND restricted='W';
CREATE VIEW margin AS SELECT seed,group_no,slot,mine,theirs,term_no,sign*(after-before) AS delta
    FROM member JOIN contrast USING(seed,mine,theirs) JOIN term USING(seed,term_no);
""")

def data(name):
    with (out/(name+".txt")).open() as f:
        next(f)
        for line in f:
            yield line.split()


def insert(name,values):
    q=",".join("?"*len(values))
    db.execute(f"INSERT INTO {name} VALUES ({q})",values)


for seed in [101,102,103,1,2,3]:
    for g,i,j,a,b,w,x,y,t in data(f"sets-{seed}"):
        if g!="100":
            continue
        if j=="0":
            insert("capability",(seed,i,a,b,w))
        insert("member",(seed,i,j,x,y,t))
    for stem,table in [("edges","continuation"),("terms","term"),("influence","contrast"),
                       ("effects","intervention"),("outcomes","outcome"),("publish","publication")]:
        for row in data(f"{stem}-{seed}"):
            insert(table,[seed]+[None if x=="-" else x for x in row])
    for row in data(f"trials-{seed}"):
        insert("proposal",(seed,row[0],row[1],row[-1],row[-2]))
for prefix in ("","more-"):
    for row in data(prefix+"roots"):
        insert("exam",row)
    for row in data(prefix+"proof"):
        if prefix:
            row.insert(1,"100" if row[1]=="reference" else "500")
        if row[5]=="W":
            insert("verified",row[:5])
assert not db.execute("PRAGMA foreign_key_check").fetchall()
assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
db.commit()
for table in ("capability","member","continuation","term","contrast","intervention","overlap","collateral","verified"):
    print(table,db.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
db.close()
