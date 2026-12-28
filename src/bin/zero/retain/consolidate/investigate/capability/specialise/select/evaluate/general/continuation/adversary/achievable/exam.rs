//! Independent panels. Keep only cohort sums and anonymised frequencies of
//! the six-history totals on one board, never labels or state keys.
use super::*;
use std::collections::BTreeMap;
const METHODS: [&str; 10] = [
    "original",
    "entry",
    "game",
    "portfolio",
    "execution",
    "simple",
    "unprotected",
    "250",
    "500",
    "750",
];
struct Test {
    a: Agent,
    heads: [Rule; 5],
    routes: [Rule; 10],
    extended: [Dictionary; 3],
}
struct Row {
    fixed: bool,
    free: bool,
    won: [bool; 10],
    changed: [bool; 10],
    open: [bool; 10],
    depth: usize,
    root: metrics::Examples,
    exit: metrics::Examples,
    sixth: [(bool, bool, bool); 3],
}
impl Test {
    fn load(d: &Dirs, s: u64) -> Self {
        let a = Agent::new(s);
        let heads = HEADS.map(|id| a.load(d, s, 1000, id, false));
        let routes = METHODS.map(|id| match id {
            "original" | "entry" => Rule::base(),
            "unprotected" => {
                let mut r = heads[2].clone();
                r.margin = 4.;
                r
            }
            "250" | "500" | "750" => a.load(d, s, id.parse().unwrap(), "execution", true),
            _ => a.load(d, s, 1000, id, true),
        });
        let extended = extension::ARMS.map(|id| extension::extended(d, &a.b, s, id));
        Self {
            a,
            heads,
            routes,
            extended,
        }
    }
    fn row(&self, x: State) -> Row {
        let a = &self.a;
        let b = &a.b;
        let (fixed, free) = oracle::ceiling(&b.dict, x);
        let mut won = [false; 10];
        let mut changed = [false; 10];
        let mut open = [false; 10];
        let mut ok = [None; 7];
        let entry = a.entry.act(b, x, NONE);
        for (i, r) in self.routes.iter().enumerate() {
            let action = |s, k| {
                if i == 0 {
                    r.act(b, s, k)
                } else {
                    a.act(r, s, k)
                }
            };
            let m = action(x, NONE).0;
            changed[i] = m != entry.0;
            open[i] = free && *ok[m as usize].get_or_insert_with(|| panels::acceptable(b, x, m));
            won[i] = prove(x, NONE, &mut 5_000_000, &action).expect("unfinished proof");
            assert!(!won[i] || open[i]);
            assert_eq!(won[i], backward(x, NONE, &mut HashMap::new(), &action));
        }
        let (depth, exit) = if free && !won[1] {
            metrics::exit(a, &self.heads, x)
        } else {
            (0, vec![])
        };
        assert_eq!(depth > 1, open[1] && !won[1]);
        let root = metrics::labels(a, &self.heads, x, NONE);
        let sixth = self.extended.each_ref().map(|dict| {
            let (mask, achievable) = oracle::ceiling(dict, x);
            assert_eq!(mask & 31, fixed);
            assert!(!free || achievable);
            let m = dict.choose(&C4, &x, 5);
            (
                mask & 32 != 0,
                achievable,
                b.dict.votes(&C4, &x)[m as usize] == 0,
            )
        });
        Row {
            fixed: fixed != 0,
            free,
            won,
            changed,
            open,
            depth,
            root,
            exit,
            sixth,
        }
    }
}
const HEADER:&str="history method fixed available original entry won retained kept_entry acquired lost changed open";
fn panel(d: &Dirs, xs: &[State], id: usize, threads: usize) {
    let mut out = log(d, &format!("panel-{id}"), HEADER);
    let mut rescues = log(
        d,
        &format!("interventions-{id}"),
        "history cohort prediction cases bank local complete",
    );
    let mut predictions = log(d, &format!("estimates-{id}"), metrics::COLUMNS);
    let mut extra = log(
        d,
        &format!("extension-{id}"),
        "history sixth new_openings sixth_alone available expanded added composed",
    );
    let mut clusters = vec![[0usize; 16]; xs.len()];
    for s in ALL {
        let test = Test::load(d, s);
        let data = par::map(xs, threads, |_, &x| test.row(x));
        metrics::report(s, "root", data.iter().map(|r| &r.root), &mut predictions);
        metrics::report(
            s,
            "exit",
            data.iter().filter(|r| r.depth > 0).map(|r| &r.exit),
            &mut predictions,
        );
        metrics::report(
            s,
            "later",
            data.iter().filter(|r| r.depth > 1).map(|r| &r.exit),
            &mut predictions,
        );
        for (cohort, minimum) in [("exit", 1), ("later", 2)] {
            metrics::repairs(
                s,
                cohort,
                data.iter().filter(|r| r.depth >= minimum).map(|r| &r.exit),
                &mut rescues,
            );
        }
        let count = |f: fn(&Row) -> bool| data.iter().filter(|r| f(r)).count();
        let fixed = count(|r| r.fixed);
        let free = count(|r| r.free);
        let original = count(|r| r.won[0]);
        let entry = count(|r| r.won[1]);
        for (i, name) in METHODS.iter().enumerate() {
            let total = data.iter().filter(|r| r.won[i]).count();
            let kept = data.iter().filter(|r| r.won[i] && r.won[0]).count();
            let held = data.iter().filter(|r| r.won[i] && r.won[1]).count();
            let changed = data.iter().filter(|r| r.changed[i]).count();
            let opened = data.iter().filter(|r| r.open[i]).count();
            writeln!(out,"{s} {name} {fixed} {free} {original} {entry} {total} {kept} {held} {} {} {changed} {opened}",total-held,entry-held).unwrap();
        }
        for (i, name) in extension::ARMS.iter().enumerate() {
            let mut col = [0usize; 4];
            for r in &data {
                let (alone, with, novel) = r.sixth[i];
                for (x, yes) in col
                    .iter_mut()
                    .zip([novel, alone, with, with && !r.free && !alone])
                {
                    *x += usize::from(yes)
                }
            }
            let [novel, alone, expanded, composed] = col;
            writeln!(
                extra,
                "{s} {name} {novel} {alone} {free} {expanded} {} {composed}",
                expanded - free
            )
            .unwrap();
        }
        for (row, r) in clusters.iter_mut().zip(data) {
            let outcomes = r
                .won
                .into_iter()
                .chain([r.free, r.won[0] && r.won[4], r.won[1] && r.won[4]])
                .chain(r.sixth.map(|v| v.1));
            for (n, yes) in row.iter_mut().zip(outcomes) {
                *n += usize::from(yes)
            }
        }
        out.flush().unwrap();
        extra.flush().unwrap();
        predictions.flush().unwrap();
        println!("panel {id} history {s} verified")
    }
    let mut freq = BTreeMap::new();
    for c in clusters {
        *freq.entry(c).or_insert(0usize) += 1
    }
    let mut f=log(d,&format!("clusters-{id}"),"original entry game portfolio execution simple unprotected 250 500 750 free retained kept_entry ordinary complement random count");
    for (v, n) in freq {
        writeln!(f, "{} {n}", v.map(|x| x.to_string()).join(" ")).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let mut seen = blocked(d);
    for s in ALL {
        for name in ["fit", "sixth", "allocation"] {
            seen.extend(old_boards(&format!("{}/{name}-{s}", d.work)))
        }
    }
    let streams = fs::read_to_string(format!("{}/streams.txt", d.out)).unwrap();
    let keys: Vec<u64> = streams
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!(keys.len(), 8);
    assert_eq!(keys.iter().collect::<HashSet<_>>().len(), keys.len());
    let mut ledger = fs::File::create_new(format!("{}/draws.txt", d.out)).unwrap();
    writeln!(ledger, "panel excluded_before excluded_after").unwrap();
    for (i, key) in keys.into_iter().enumerate() {
        let prior = seen.len();
        let xs = draw(&mut seen, key, threads);
        assert_eq!(seen.len(), prior + 600);
        writeln!(ledger, "{i} {prior} {}", seen.len()).unwrap();
        panel(d, &xs, i, threads);
    }
}
