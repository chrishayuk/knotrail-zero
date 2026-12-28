//! Counterfactual proof replay. Inputs are frozen direct policies and past
//! teacher positions. No exam position or tactical label enters a proposal.
use super::*;
use std::io::BufWriter;
type File = BufWriter<fs::File>;
fn prior_run() -> Dirs {
    Dirs {
        work: "work/behaviour".into(),
        out: "results/behaviour".into(),
    }
}
fn scratch(d: &Dirs, s: u64, id: &str) -> File {
    BufWriter::new(fs::File::create(format!("{}/{id}-{s}.txt", d.work)).unwrap())
}
#[derive(Clone, Copy)]
struct Node {
    x: State,
    k: usize,
    c: Options,
}
struct Lab {
    p: Shared,
    xs: Vec<State>,
    patches: Vec<Patch>,
    ids: RefCell<HashMap<(State, usize), usize>>,
    nodes: RefCell<Vec<Node>>,
}
fn pick(c: &Options, v: u8) -> Move {
    if v < 5 {
        c.actions[v as usize]
    } else {
        c.solos[v as usize - 5]
    }
}
impl Lab {
    fn new(s: u64) -> Self {
        let p = bank(s);
        Self {
            xs: fit::roots(&p.a.b, s),
            p,
            patches: organise::ranked(&prior_run(), s, 896),
            ids: RefCell::new(HashMap::new()),
            nodes: RefCell::new(vec![]),
        }
    }
    fn fetch(&self, x: State, k: usize) -> (usize, Node) {
        let i = *self.ids.borrow_mut().entry((x, k)).or_insert_with(|| {
            let c = self.p.options(x, k);
            let mut nodes = self.nodes.borrow_mut();
            let i = nodes.len();
            nodes.push(Node { x, k, c });
            i
        });
        (i, self.nodes.borrow()[i])
    }
    fn node(&self, i: usize) -> Node {
        self.nodes.borrow()[i]
    }
    fn won(&self, x: State, k: usize, f: impl Fn(usize, Node) -> Move) -> bool {
        prove(x, k, &mut 5_000_000, &|y, j| {
            let (i, n) = self.fetch(y, j);
            f(i, n)
        })
        .unwrap()
    }
    fn trace(&self, x: State, p: &Plan) -> Trace {
        let ids = RefCell::new(vec![]);
        let win = self.won(x, NONE, |i, n| {
            ids.borrow_mut().push(i);
            p.act(&n.c)
        });
        Trace {
            win,
            ids: ids.into_inner(),
        }
    }
    // One concrete defence against p, keeping the controller at every step.
    fn defence(&self, x: State, p: &Plan) -> Vec<usize> {
        let mut line = vec![];
        let (mut x, mut k) = (x, NONE);
        loop {
            let (i, n) = self.fetch(x, k);
            line.push(i);
            let (m, j) = p.act(&n.c);
            let t = C4.play(&x, m);
            if let Some(z) = C4.outcome(&t) {
                assert!(z >= 0.);
                return line;
            }
            let mut more = false;
            for &r in C4.moves(&t).as_slice() {
                let u = C4.play(&t, r);
                if C4.outcome(&u).is_some() {
                    return line;
                }
                if !self.won(u, j, |_, n| p.act(&n.c)) {
                    x = u;
                    k = j;
                    more = true;
                    break;
                }
            }
            assert!(more)
        }
    }
}
struct Trace {
    win: bool,
    ids: Vec<usize>,
}
fn saving(a: bool, b: bool) -> usize {
    usize::from(a && !b)
}
pub(in super::super) fn run(d: &Dirs, threads: usize, action: &str, _args: &[String]) {
    match action {
        a if a.starts_with("trust-") => trust::run(d, threads, &a[6..], _args),
        "sample" => {
            par::map(&ALL, threads, |_, &s| sample(d, s));
        }
        "seal" => examine::seal(d, threads),
        "play" => examine::play(d, threads, arg(_args, "key", 238100u64)),
        "move" => examine::recommend(d, _args),
        "lock" => {
            par::map(&ALL, threads, |_, &s| context::lock(d, s));
        }
        "context" => {
            fs::create_dir(format!("{}/rules", d.out)).unwrap();
            par::map(&ALL, threads, |_, &s| context::run(d, s));
        }
        "prepare" => prepare(d, threads),
        "oracle" => {
            par::map(&ALL, threads, |_, &s| oracle::run(d, s));
        }
        "map" => {
            par::map(&ALL, threads, |_, &s| mapping::run(d, s));
        }
        _ => panic!("unknown interference stage"),
    }
}
mod mapping;

mod oracle;

mod context;
fn prepare(d: &Dirs, threads: usize) {
    let mut seen = blocked(&previous_run());
    assert_eq!(seen.len(), 7_089_170);
    for run in [previous_run(), prior_run()] {
        let data = fs::read_to_string(format!("{}/streams.txt", run.out)).unwrap();
        for key in data.split_whitespace() {
            draw(&mut seen, key.parse().unwrap(), threads);
        }
        println!("excluded {}", seen.len());
    }
    assert_eq!(seen.len(), 7_093_970);
    let mut items = seen.into_iter().collect::<Vec<_>>();
    items.sort_unstable();
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
    for x in items {
        f.write_all(&x.mine.to_le_bytes()).unwrap();
        f.write_all(&x.theirs.to_le_bytes()).unwrap()
    }
}

mod examine;

// Post-fit identity check on the old 128 failures. Independently rebuild the
// bank from the original components, and verify the compiled actions against
// the frozen portable player. No examination key is read in this stage.
fn sample(d: &Dirs, s: u64) {
    let p = Shared::new(s);
    let deployed = bank(s);
    let xs = confused(s, &p);
    let mut repaired = BTreeSet::new();
    for row in fs::read_to_string(format!("results/behaviour/patches-{s}.txt"))
        .unwrap()
        .lines()
        .skip(1)
    {
        let mut fields = row.split_whitespace();
        if fields.next().unwrap().parse::<usize>().unwrap() >= 10 {
            repaired.insert(fields.next().unwrap().parse::<usize>().unwrap());
        }
    }
    let mut w = log(
        d,
        &format!("sample-{s}"),
        "index previous_repair basic locked votes depth4 depth6 support",
    );
    let variants = ["step10", "lock10", "votes", "depth4", "depth6", "support"]
        .map(|m| context::Model::read(&format!("{}/rules/{s}-{m}.txt", d.out)));
    let base = ab();
    for (i, &x) in xs.iter().enumerate() {
        assert!(!stamp(x, |y, k| base.act(&deployed.options(y, k))));
        let memo = RefCell::new(HashMap::new());
        let wins = variants.each_ref().map(|m| {
            stamp(x, |y, k| {
                let c = *memo.borrow_mut().entry((y, k)).or_insert_with(|| {
                    let o = p.options(y, k);
                    let deployed = deployed.options(y, k);
                    assert_eq!(
                        (o.key, o.actions, o.solos),
                        (deployed.key, deployed.actions, deployed.solos)
                    );
                    for (j, mv) in o.solos.iter().enumerate() {
                        assert_eq!(*mv, (p.a.b.dict.choose(&C4, &y, j), j))
                    }
                    o
                });
                m.direct(&p, Node { x: y, k, c })
            })
        });
        writeln!(
            w,
            "{i} {} {}",
            usize::from(repaired.contains(&i)),
            wins.map(|v| usize::from(v).to_string()).join(" ")
        )
        .unwrap()
    }
}

mod trust;
