//! Run a function over items on several threads, results in order.
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;

pub fn map<T: Sync, R: Send>(
    items: &[T],
    threads: usize,
    f: impl Fn(usize, &T) -> R + Sync,
) -> Vec<R> {
    let next = AtomicUsize::new(0);
    let out = Mutex::new(Vec::with_capacity(items.len()));
    std::thread::scope(|scope| {
        for _ in 0..threads.max(1) {
            scope.spawn(|| {
                let mut mine = vec![];
                loop {
                    let i = next.fetch_add(1, Ordering::Relaxed);
                    if i >= items.len() {
                        break;
                    }
                    mine.push((i, f(i, &items[i])));
                }
                out.lock().unwrap().extend(mine);
            });
        }
    });
    let mut all = out.into_inner().unwrap();
    all.sort_by_key(|p| p.0);
    all.into_iter().map(|p| p.1).collect()
}
