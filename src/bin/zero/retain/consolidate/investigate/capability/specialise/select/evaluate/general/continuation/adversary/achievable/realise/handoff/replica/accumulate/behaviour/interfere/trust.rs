//! TRAINING, qualification and examination are read in separate stages.
//! Only the final examination draws new solver-classified positions.
use super::*;
pub(super) fn prior() -> Dirs {
    Dirs {
        out: "results/interfere".into(),
        work: "work/interfere".into(),
    }
}
const WAVE: usize = 4096;
fn reflect(x: State) -> State {
    let rev = |mut v: u64| {
        let mut w = 0;
        for i in 0..6 {
            w |= u64::from((v as u8).reverse_bits() >> 1) << (8 * i);
            v >>= 8
        }
        w
    };
    State {
        mine: rev(x.mine),
        theirs: rev(x.theirs),
    }
}
fn draw_game(arm: usize, w: usize, i: usize) -> Option<State> {
    let key = 239000 + w as u64 * 10 + arm as u64;
    if arm == 0 {
        return knotrail_zero::exam::weak_position(&C4, 16..30, key, i as u64).map(|t| t.1);
    }
    let mut rng = Rng::of(key, 49, i as u64);
    let mut x = C4.start();
    for _ in 0..16 + rng.below(14) {
        let legal = C4.moves(&x);
        x = C4.play(&x, legal.as_slice()[rng.below(legal.as_slice().len())]);
        if C4.outcome(&x).is_some() {
            return None;
        }
    }
    Some(x)
}
fn prepare(d: &Dirs, threads: usize) {
    let prev = prior();
    let mut seen = blocked(&prev);
    assert_eq!(seen.len(), 7_093_970);
    let keys = fs::read_to_string(format!("{}/streams.txt", prev.out)).unwrap();
    for key in keys.split_whitespace() {
        draw(&mut seen, key.parse().unwrap(), threads);
    }
    assert_eq!(seen.len(), 7_096_370);
    let mut ledger = log(
        d,
        "populations",
        "wave source starts attempts excluded_after",
    );
    for w in 0..2 {
        let mut xs = BufWriter::new(fs::File::create_new(format!("{}/wave-{w}", d.work)).unwrap());
        for arm in 0..2 {
            let (mut found, mut start) = (0, 0);
            while found < WAVE {
                let ids = (start..start + 1024).collect::<Vec<_>>();
                for (k, s) in par::map(&ids, threads, |_, &k| (k, draw_game(arm, w, k))) {
                    let Some(x) = s else { continue };
                    if !seen.insert(canonical(x)) {
                        continue;
                    }
                    writeln!(xs, "{} {}", x.mine, x.theirs).unwrap();
                    found += 1;
                    if found == WAVE {
                        writeln!(ledger, "{w} {arm} {found} {} {}", k + 1, seen.len()).unwrap();
                        break;
                    }
                }
                start += 1024;
            }
            println!("wave {w} source {arm} registered")
        }
    }
    assert_eq!(seen.len(), 7_096_370 + 4 * WAVE);
    let mut v = seen.into_iter().collect::<Vec<_>>();
    v.sort_unstable();
    let mut f = BufWriter::new(fs::File::create_new(format!("{}/mask", d.work)).unwrap());
    for x in v {
        f.write_all(&x.mine.to_le_bytes()).unwrap();
        f.write_all(&x.theirs.to_le_bytes()).unwrap()
    }
}
pub(super) fn run(d: &Dirs, threads: usize, action: &str, args: &[String]) {
    match action {
        a if a.starts_with("sym-") => symmetry::run(d, threads, &a[4..], args),
        "probe" => probe::run(d, threads),
        "prepare" => prepare(d, threads),
        "support" => {
            par::map(&ALL, threads, |_, &s| evidence::qualify(d, s));
        }
        "play" => examine::matches(
            d,
            threads,
            arg(args, "key", 239100u64),
            examine::Campaign::Trust,
        ),
        "seal" => examine::examine(d, threads, examine::Campaign::Trust),
        _ => panic!("unknown TRUST stage"),
    }
}

use context::{
    Model, RuleTree,
    RuleTree::{Test, Use},
    DEFAULT,
};
mod evidence;
mod probe;
mod symmetry;
const LIMITS: [usize; 6] = [1, 2, 5, 10, 25, 50];
fn read_states(path: &str) -> Vec<State> {
    fs::read_to_string(path)
        .unwrap()
        .lines()
        .map(|l| {
            let (a, b) = l.split_once(' ').unwrap();
            State {
                mine: a.parse().unwrap(),
                theirs: b.parse().unwrap(),
            }
        })
        .collect()
}
fn rules(d: &Dirs, s: u64, name: &str) -> String {
    format!("{}/rules/{s}-{name}.txt", d.out)
}
fn save(d: &Dirs, s: u64, name: &str, m: &Model) {
    let path = rules(d, s, name);
    fs::write(&path, m.text()).unwrap();
    assert_eq!(m.rules, Model::read(&path).rules)
}
// Stable IDs in address order, traversing the false child before the true child.
enum Index {
    Leaf(Option<usize>),
    Fork(u32, Box<[Index; 2]>),
}
impl Index {
    fn build(t: &RuleTree, cell: usize, out: &mut Vec<(usize, u8)>) -> Self {
        match t {
            Use(DEFAULT) => Self::Leaf(None),
            Use(v) => {
                out.push((cell, *v));
                Self::Leaf(Some(out.len() - 1))
            }
            Test(q, c) => Self::Fork(
                *q,
                Box::new(c.each_ref().map(|a| Self::build(a, cell, out))),
            ),
        }
    }
    fn find(&self, bits: &[u32]) -> Option<usize> {
        match self {
            Self::Leaf(i) => *i,
            Self::Fork(q, c) => c[usize::from(bits.binary_search(q).is_ok())].find(bits),
        }
    }
    fn prune(&self, labels: &[(usize, u8)], keep: &[bool]) -> RuleTree {
        match self {
            Self::Leaf(Some(i)) if keep[*i] => Use(labels[*i].1),
            Self::Leaf(_) => Use(DEFAULT),
            Self::Fork(q, c) => {
                let [l, r] = c.each_ref().map(|a| a.prune(labels, keep));
                if l == r {
                    l
                } else {
                    Test(*q, Box::new([l, r]))
                }
            }
        }
    }
}
#[derive(Clone, Copy)]
struct Action {
    base: Move,
    edit: Move,
    id: Option<usize>,
}
impl Action {
    fn choose(self, on: impl Fn(usize) -> bool) -> Move {
        if self.id.is_some_and(on) {
            self.edit
        } else {
            self.base
        }
    }
}
struct Study {
    p: Shared,
    base: Plan,
    index: Vec<Index>,
    labels: Vec<(usize, u8)>,
    memo: RefCell<HashMap<(State, usize), Action>>,
}
impl Study {
    fn new(s: u64) -> Self {
        let m = Model::read(&rules(&prior(), s, "lock10"));
        let mut labels = vec![];
        let index = m
            .rules
            .iter()
            .enumerate()
            .map(|(a, t)| Index::build(t, a, &mut labels))
            .collect();
        let st = Self {
            p: bank(s),
            base: ab(),
            index,
            labels,
            memo: RefCell::new(HashMap::new()),
        };
        assert_eq!(st.filter(&vec![true; st.labels.len()]).rules, m.rules);
        st
    }
    fn filter(&self, keep: &[bool]) -> Model {
        let mut m = Model::empty();
        m.rules = self
            .index
            .iter()
            .map(|t| t.prune(&self.labels, keep))
            .collect();
        m
    }
    fn action(&self, x: State, k: usize) -> Action {
        *self.memo.borrow_mut().entry((x, k)).or_insert_with(|| {
            let c = self.p.options(x, k);
            let t = &self.index[c.key];
            let id = match t {
                Index::Leaf(i) => *i,
                _ => t.find(&context::active(&self.p, Node { x, k, c })),
            };
            let base = self.base.act(&c);
            let edit = id.map_or(base, |i| pick(&c, self.labels[i].1));
            Action { base, edit, id }
        })
    }
    fn win(&self, x: State, on: impl Fn(usize) -> bool) -> bool {
        stamp(x, |y, k| self.action(y, k).choose(&on))
    }
}

pub(super) fn roster(d: &Dirs, s: u64) -> (Vec<String>, Vec<Model>, Vec<bool>) {
    let mut names = vec![
        "entry".to_string(),
        "ab".into(),
        "archive".into(),
        "full".into(),
    ];
    names.extend(LIMITS.map(|n| format!("n{n}")));
    names.extend(["draft".into(), "adaptive".into()]);
    let ms = names[3..]
        .iter()
        .map(|m| Model::read(&rules(d, s, m)))
        .collect();
    let accepted = vec![false; names.len()];
    (names, ms, accepted)
}
pub(super) fn mirrors(
    d: &Dirs,
    s: u64,
    xs: &[State],
    names: &[String],
    ms: &[Model],
    rows: &[examine::PanelRow],
) {
    let st = Study::new(s);
    evidence::attribution(d, s, &st, xs, rows);
    let mut out=log(d,&format!("mirror-{s}"),"method wins mirrored_wins both gains gains_still_win gains_still_gain changed_sites mirrored_change same_leaf mirrored_move same_owner_and_move");
    let mut counts = vec![[0usize; 6 + 5]; ms.len() + 1];
    for (&x, r) in xs.iter().zip(rows) {
        st.memo.borrow_mut().clear();
        let mirror = reflect(x);
        assert_eq!(canonical(x), canonical(mirror));
        let b = st.win(mirror, |_| false);
        let mut n = vec![r.result[1]];
        n.extend_from_slice(&r.result[3..]);
        for (i, &won) in n.iter().enumerate() {
            let act = |x, k| {
                if i == 0 {
                    st.action(x, k).base
                } else {
                    ms[i - 1].direct(
                        &st.p,
                        Node {
                            x,
                            k,
                            c: st.p.options(x, k),
                        },
                    )
                }
            };
            let w = if i == 0 { b } else { stamp(mirror, act) };
            let gain = won && !n[0];
            let z = &mut counts[i];
            for (a, v) in z
                .iter_mut()
                .zip([won, w, won && w, gain, gain && w, gain && w && !b])
            {
                *a += usize::from(v)
            }
            if !gain {
                continue;
            }
            // Each board and incoming controller once per newly won proof. Keep the
            // controller fixed under reflection, even if the mirrored play diverges.
            let sites = RefCell::new(HashSet::new());
            assert!(stamp(x, |y, k| {
                sites.borrow_mut().insert((y, k));
                act(y, k)
            }));
            for (y, k) in sites.into_inner() {
                let a = st.action(y, k);
                let chosen = act(y, k);
                if chosen == a.base {
                    continue;
                }
                assert_eq!(chosen, a.edit);
                let other = st.action(reflect(y), k);
                let m = act(reflect(y), k);
                let active = m != other.base;
                let sites: &mut [usize; 5] = (&mut z[6..]).try_into().unwrap();
                for (u, v) in sites.iter_mut().zip([
                    true,
                    active,
                    active && a.id == other.id,
                    m.0 == 6 - chosen.0,
                    m == (6 - chosen.0, chosen.1),
                ]) {
                    *u += usize::from(v)
                }
            }
        }
    }
    for (name, n) in std::iter::once(&names[1]).chain(&names[3..]).zip(counts) {
        writeln!(out, "{name} {}", n.map(|v| v.to_string()).join(" ")).unwrap();
    }
}
