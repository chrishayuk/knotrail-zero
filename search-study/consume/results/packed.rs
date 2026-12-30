// Generated from the saved rules. No learner uses this file.
#[inline]
fn packed(a: u64, b: u64) -> u64 {
    let empty = !(a | b);
    let ray0 = (((empty) << 9) & 0xfefefefefefefe00u64) | (((empty) << 18) & 0xfcfcfcfcfcfc0000u64) | (((empty) << 27) & 0xf8f8f8f8f8000000u64) | (((empty) << 36) & 0xf0f0f0f000000000u64) | (((empty) << 45) & 0xe0e0e00000000000u64) | (((empty) << 54) & 0xc0c0000000000000u64) | (((empty) << 63) & 0x8000000000000000u64);
let ray1 = (((empty) << 8) & 0xffffffffffffff00u64) | (((empty) << 16) & 0xffffffffffff0000u64) | (((empty) << 24) & 0xffffffffff000000u64) | (((empty) << 32) & 0xffffffff00000000u64) | (((empty) << 40) & 0xffffff0000000000u64) | (((empty) << 48) & 0xffff000000000000u64) | (((empty) << 56) & 0xff00000000000000u64);
let ray2 = (((empty) << 7) & 0x7f7f7f7f7f7f7f00u64) | (((empty) << 14) & 0x3f3f3f3f3f3f0000u64) | (((empty) << 21) & 0x1f1f1f1f1f000000u64) | (((empty) << 28) & 0xf0f0f0f00000000u64) | (((empty) << 35) & 0x707070000000000u64) | (((empty) << 42) & 0x303000000000000u64) | (((empty) << 49) & 0x100000000000000u64);
let ray3 = (((empty) << 1) & 0xfefefefefefefefeu64) | (((empty) << 2) & 0xfcfcfcfcfcfcfcfcu64) | (((empty) << 3) & 0xf8f8f8f8f8f8f8f8u64) | (((empty) << 4) & 0xf0f0f0f0f0f0f0f0u64) | (((empty) << 5) & 0xe0e0e0e0e0e0e0e0u64) | (((empty) << 6) & 0xc0c0c0c0c0c0c0c0u64) | (((empty) << 7) & 0x8080808080808080u64);
let ray4 = (((empty) >> 1) & 0x7f7f7f7f7f7f7f7fu64) | (((empty) >> 2) & 0x3f3f3f3f3f3f3f3fu64) | (((empty) >> 3) & 0x1f1f1f1f1f1f1f1fu64) | (((empty) >> 4) & 0xf0f0f0f0f0f0f0fu64) | (((empty) >> 5) & 0x707070707070707u64) | (((empty) >> 6) & 0x303030303030303u64) | (((empty) >> 7) & 0x101010101010101u64);
let ray5 = (((empty) >> 7) & 0xfefefefefefefeu64) | (((empty) >> 14) & 0xfcfcfcfcfcfcu64) | (((empty) >> 21) & 0xf8f8f8f8f8u64) | (((empty) >> 28) & 0xf0f0f0f0u64) | (((empty) >> 35) & 0xe0e0e0u64) | (((empty) >> 42) & 0xc0c0u64) | (((empty) >> 49) & 0x80u64);
let ray6 = (((empty) >> 8) & 0xffffffffffffffu64) | (((empty) >> 16) & 0xffffffffffffu64) | (((empty) >> 24) & 0xffffffffffu64) | (((empty) >> 32) & 0xffffffffu64) | (((empty) >> 40) & 0xffffffu64) | (((empty) >> 48) & 0xffffu64) | (((empty) >> 56) & 0xffu64);
let ray7 = (((empty) >> 9) & 0x7f7f7f7f7f7f7fu64) | (((empty) >> 18) & 0x3f3f3f3f3f3fu64) | (((empty) >> 27) & 0x1f1f1f1f1fu64) | (((empty) >> 36) & 0xf0f0f0fu64) | (((empty) >> 45) & 0x70707u64) | (((empty) >> 54) & 0x303u64) | (((empty) >> 63) & 0x1u64);
    let mut marked = 0;
    loop {
        let mut possible = 0;
        for (ours, theirs) in [(a,b),(b,a)] {
            possible |= ray0 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked)) << 9) & 0xfefefefefefefe00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 8) & 0xffffffffffffff00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 7) & 0x7f7f7f7f7f7f7f00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 1) & 0xfefefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 1) & 0x7f7f7f7f7f7f7f7fu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 7) & 0xfefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 8) & 0xffffffffffffffu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) >> 9) & 0x7f7f7f7f7f7f7fu64);
possible |= ray1 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked)) << 8) & 0xffffffffffffff00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) >> 8) & 0xffffffffffffffu64);
possible |= ray2 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 9) & 0xfefefefefefefe00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 8) & 0xffffffffffffff00u64) & ((((empty) | (ours & !marked) | (theirs & !marked)) << 7) & 0x7f7f7f7f7f7f7f00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 1) & 0xfefefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 1) & 0x7f7f7f7f7f7f7f7fu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) >> 7) & 0xfefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 8) & 0xffffffffffffffu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 9) & 0x7f7f7f7f7f7f7fu64);
possible |= ray3 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked)) << 1) & 0xfefefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) >> 1) & 0x7f7f7f7f7f7f7f7fu64);
possible |= ray4 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) << 1) & 0xfefefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked)) >> 1) & 0x7f7f7f7f7f7f7f7fu64);
possible |= ray5 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 9) & 0xfefefefefefefe00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 8) & 0xffffffffffffff00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) << 7) & 0x7f7f7f7f7f7f7f00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 1) & 0xfefefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 1) & 0x7f7f7f7f7f7f7f7fu64) & ((((empty) | (ours & !marked) | (theirs & !marked)) >> 7) & 0xfefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 8) & 0xffffffffffffffu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 9) & 0x7f7f7f7f7f7f7fu64);
possible |= ray6 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) << 8) & 0xffffffffffffff00u64) & ((((empty) | (ours & !marked) | (theirs & !marked)) >> 8) & 0xffffffffffffffu64);
possible |= ray7 & ours & !marked & ((((empty) | (ours & !marked) | (theirs & !marked) | (theirs & marked)) << 9) & 0xfefefefefefefe00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 8) & 0xffffffffffffff00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 7) & 0x7f7f7f7f7f7f7f00u64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) << 1) & 0xfefefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 1) & 0x7f7f7f7f7f7f7f7fu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 7) & 0xfefefefefefefeu64) & ((((empty) | (ours & !marked) | (theirs & !marked) | (ours & marked) | (theirs & marked)) >> 8) & 0xffffffffffffffu64) & ((((empty) | (ours & !marked) | (theirs & !marked)) >> 9) & 0x7f7f7f7f7f7f7fu64);
        }
        let next = marked | ((a | b) & !possible);
        if next == marked { return next; }
        marked = next;
    }
}

fn inspect(run: &Run, s: State, boards_only: bool) {
    let reference=run.marks(s,67);
    assert_eq!(reference,run.marks(s,63));
    assert_eq!(reference,packed(s.mine,s.theirs));
    if boards_only || ENV.outcome(&s).is_some() || ENV.moves(&s).as_slice().contains(&64) {
        println!("{reference} 0");
        return
    }
    let mut actions=0;
    for models in run.variants.chunks_exact(3) {
        let first=run.scores(s,&models[0]);
        for q in &models[1..] {assert_eq!(first,run.scores(s,q));}
        actions+=first.1.len();
    }
    println!("{reference} {actions}");
}

fn measure(run: &Run, boards: &[State], reps: usize) {
    let width=run.variants.len();
    for rep in 0..reps {
        for t in 0..width {
            let id=(t+rep)%width;
            let model=&run.variants[id];
            let start=cpu();
            for _ in 0..8 {
                for &s in boards {
                    std::hint::black_box(run.best(std::hint::black_box(s),model));
                }
            }
            let dt=(cpu()-start)/(8*boards.len()) as f64;
            println!("{rep} {id} {dt}");
        }
    }
}

fn main() {
    let args:Vec<_>=std::env::args().collect();
    let run=Run::open(args[1].parse().unwrap(),"compiled");
    let mut all=vec![];
    for line in std::io::stdin().lines(){
        let text=line.unwrap();
        let mut it=text.split_whitespace().map(|v|v.parse().unwrap());
        let s=State{mine:it.next().unwrap(),theirs:it.next().unwrap()};
        assert_eq!(s.mine & s.theirs,0);
        if args[2]=="time" { all.push(s); } else {inspect(&run,s,args[2]=="masks");}
    }
    if args[2]=="time"{ measure(&run,&all,18); }
}
