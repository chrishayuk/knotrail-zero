//! Solve only the game induced by the experts' suggestions. No solver
//! labels, no unconstrained moves. Only this diagnostic can look ahead.
use super::*;
struct Node {
    votes: [u128; 7],
    won: u128,
    known: u128,
    flexible: Option<bool>,
}
struct Tree<'a> {
    dict: &'a Dictionary,
    states: HashMap<State, Node>,
    left: usize,
}
impl Tree<'_> {
    fn moves(&mut self, s: State) -> Option<[u128; 7]> {
        if let Some(n) = self.states.get(&s) {
            return Some(n.votes);
        }
        self.left = self.left.checked_sub(1)?;
        let mut votes = [0; 7];
        votes.copy_from_slice(&self.dict.votes(&C4, &s)[..7]);
        self.states.insert(
            s,
            Node {
                votes,
                won: 0,
                known: 0,
                flexible: None,
            },
        );
        Some(votes)
    }
    fn fixed(&mut self, s: State, mask: u128) -> Option<u128> {
        let votes = self.moves(s)?;
        let node = &self.states[&s];
        let todo = mask & !node.known;
        let mut won = mask & node.won;
        if todo == 0 {
            return Some(won);
        }
        for (m, ids) in votes.iter().enumerate() {
            let mut keep = todo & ids;
            if keep == 0 {
                continue;
            }
            let t = C4.play(&s, m as u8);
            match C4.outcome(&t) {
                Some(z) if z >= 0. => keep = 0,
                Some(_) => (),
                None => {
                    for &r in C4.moves(&t).as_slice() {
                        let u = C4.play(&t, r);
                        if C4.outcome(&u).is_some() {
                            keep = 0;
                            break;
                        }
                        keep = self.fixed(u, keep)?;
                        if keep == 0 {
                            break;
                        }
                    }
                }
            }
            won |= keep;
        }
        let node = self.states.get_mut(&s).unwrap();
        node.known |= mask;
        node.won |= won;
        Some(won)
    }
    fn free(&mut self, s: State) -> Option<bool> {
        let votes = self.moves(s)?;
        let node = &self.states[&s];
        if node.won != 0 {
            return Some(true);
        }
        if let Some(z) = node.flexible {
            return Some(z);
        }
        let mut win = false;
        'choice: for (m, &v) in votes.iter().enumerate() {
            if v == 0 {
                continue;
            }
            let t = C4.play(&s, m as u8);
            if let Some(z) = C4.outcome(&t) {
                if z < 0. {
                    win = true;
                    break;
                }
                continue;
            }
            for &r in C4.moves(&t).as_slice() {
                let u = C4.play(&t, r);
                if C4.outcome(&u).is_some() || !self.free(u)? {
                    continue 'choice;
                }
            }
            win = true;
            break;
        }
        self.states.get_mut(&s).unwrap().flexible = Some(win);
        Some(win)
    }
}
pub(super) fn run(d: &Dirs, threads: usize) {
    let roots = open_roots();
    assert_eq!(roots.len(), 600);
    let mut out = log(
        d,
        "oracle",
        "seed experts root ply options fixed_mask flexible states",
    );
    for n in [2, 100] {
        for s in ALL {
            let path = folder(&archive(), s);
            let ps = if n == 2 {
                vec![
                    read(&path, 500, "route").policy,
                    read(&path, 100, "reference").policy,
                ]
            } else {
                history(s)
            };
            let dict = Dictionary::new(&C4, &ps);
            let first = direct(&ps[0]);
            let last = direct(ps.last().unwrap());
            let records = par::map(&roots, threads, |i, &r| {
                let mut tree = Tree {
                    dict: &dict,
                    states: HashMap::new(),
                    left: 2_000_000,
                };
                let count = tree.moves(r).unwrap().iter().filter(|&&v| v != 0).count();
                let fixed = tree.fixed(r, (1 << n) - 1).expect("fixed budget");
                if n == 2 || i % 20 == 0 {
                    assert_eq!(fixed & 1 != 0, check(&first, r).0 == 'W');
                    assert_eq!((fixed >> (n - 1)) & 1 != 0, check(&last, r).0 == 'W')
                }
                let free = match tree.free(r) {
                    Some(true) => 'W',
                    Some(false) => 'F',
                    None => '?',
                };
                format!(
                    "{s} {n} {i} {} {count} {fixed:x} {free} {}",
                    C4.ply(&r),
                    tree.states.len()
                )
            });
            for row in records {
                writeln!(out, "{row}").unwrap()
            }
            out.flush().unwrap();
            println!("oracle {s} {n}");
        }
    }
}
pub(super) fn ceiling(d: &Dictionary, r: State) -> (u128, bool) {
    let mut tree = Tree {
        dict: d,
        states: HashMap::new(),
        left: 2_000_000,
    };
    let fixed = tree.fixed(r, (1 << d.count()) - 1).unwrap();
    (fixed, tree.free(r).unwrap())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn each_expert_must_win_its_own_continuation() {
        let p = Policy::from_text("move-term 2 0 0,1,8\n").unwrap();
        let ps = [Policy::default(), p];
        let d = Dictionary::new(&C4, &ps);
        let mut rng = Rng::new(106);
        for _ in 0..100 {
            let mut r = C4.start();
            while C4.outcome(&r).is_none() && C4.ply(&r) < 20 {
                let ms = C4.moves(&r);
                r = C4.play(&r, ms.m[rng.below(ms.n.into())]);
            }
            if C4.outcome(&r).is_none() {
                let (fixed, free) = ceiling(&d, r);
                for (j, p) in ps.iter().enumerate() {
                    assert_eq!(fixed & (1 << j) != 0, check(&direct(p), r).0 == 'W')
                }
                assert!(fixed == 0 || free)
            }
        }
    }
}
