//! Championship II Direct fallback. Only the generic observation operations are shared.
//! The mixed shapes, filters, four inputs per table and 65,536 scalars come from Core.
use super::*;
use knotrail_zero::game::C4;
use miner::cells;
use observe::{Layout, View};
pub(super) fn install(b: &mut Build, v: &J) {
    b.ed.push(Edit::PutNode(F1, body("mirrored_sum", &[])));
    let mut links = vec![];
    for x in v["shapes"].as_array().unwrap() {
        links.push((
            "shape",
            b.node(body(
                "pattern",
                &[("mask", Value::Uint(x.as_u64().unwrap()))],
            )),
        ));
    }
    for row in v["filters"].as_array().unwrap() {
        links.push((
            "filter",
            b.node(body(
                "allow",
                &[
                    ("field", Value::Int(row[0].as_i64().unwrap())),
                    ("mask", Value::Int(row[1].as_i64().unwrap())),
                ],
            )),
        ));
    }
    let names: Vec<_> = (0..256).map(|i| format!("value{i:03}")).collect();
    for row in v["rows"].as_array().unwrap() {
        let mut props = vec![];
        for (k, val) in names.iter().zip(row[1].as_array().unwrap()) {
            props.push((
                k.as_str(),
                Value::Float(f32::from_bits(val.as_u64().unwrap() as u32) as f64),
            ))
        }
        assert_eq!(props.len(), 256);
        let id = b.node(body("four_inputs", &props));
        let fields = row[0]
            .as_array()
            .unwrap()
            .iter()
            .map(|x| {
                let f = b.node(body(
                    "mixed_input",
                    &[("index", Value::Int(x.as_i64().unwrap()))],
                ));
                ("argument", f)
            })
            .collect();
        b.row(id, fields);
        links.push(("lookup", id));
    }
    b.row(F1, links);
}
struct Base {
    layout: Layout,
    v: View,
    gate: Layout,
    u: View,
    filter: Vec<(usize, u8)>,
    tables: Vec<([usize; 4], Vec<f32>)>,
    used: Vec<usize>,
}
impl Base {
    fn load(g: &Graph) -> Self {
        let mut shape = vec![];
        let mut filter = vec![];
        let mut tables = vec![];
        let mut used = vec![];
        assert_eq!(target(&links(g, ROOT)[0], "fallback"), F1);
        for link in links(g, F1) {
            let r = g.get(link.target).unwrap().record;
            match link.record.label {
                "shape" => {
                    if let Some(Value::Uint(x)) = r.get("mask") {
                        shape.push(x)
                    } else {
                        panic!()
                    }
                }
                "filter" => filter.push((int(r, "field") as usize, int(r, "mask") as u8)),
                "lookup" => {
                    let args = links(g, link.target);
                    assert_eq!(args.len(), 4);
                    let a: [usize; 4] = std::array::from_fn(|i| {
                        int(g.get(target(&args[i], "argument")).unwrap().record, "index") as usize
                    });
                    used.extend(a);
                    let weights: Vec<_> = r
                        .properties()
                        .enumerate()
                        .map(|(i, (k, v))| {
                            assert_eq!(k, format!("value{i:03}"));
                            if let Value::Float(w) = v {
                                w as f32
                            } else {
                                panic!()
                            }
                        })
                        .collect();
                    assert_eq!(weights.len(), 256);
                    tables.push((a, weights));
                }
                _ => panic!(),
            }
        }
        used.sort_unstable();
        used.dedup();
        let layout = Layout::new("mixed", &shape);
        let gate = Layout::new("spread", &[0xf, 0x1010101, 0x1020408]);
        Self {
            v: layout.view(),
            u: gate.view(),
            layout,
            gate,
            filter,
            tables,
            used,
        }
    }
    fn decide(&mut self, line: &str) -> usize {
        let mut s = C4.start();
        for c in line.bytes() {
            s = C4.play(&s, c - b'0')
        }
        self.layout.observe(&s, &mut self.v);
        self.gate.observe(&s, &mut self.u);
        let l = self.u.legal;
        let mut allow = l;
        for &(id, mask) in &self.filter {
            let mut hits = 0;
            for c in cells(l) {
                if (1 << self.gate.fields[id].read(&self.u, c)) & mask != 0 {
                    hits |= 1 << c
                }
            }
            if hits != 0 {
                allow = hits;
                break;
            }
        }
        let mut open = [0u64; 7];
        for &(m, _) in &self.gate.edges {
            let z = m & l;
            if m.count_ones() == 4
                && (m & s.mine).count_ones() == 2
                && m & s.theirs == 0
                && z.count_ones() == 2
            {
                for i in cells(z) {
                    open[i % 8] |= z ^ (1 << i)
                }
            }
        }
        let mut fork = 0;
        for i in cells(allow) {
            if open[i % 8].count_ones() >= 2 {
                fork |= 1 << i
            }
        }
        if fork != 0 {
            allow = fork
        }
        let mut best = f32::NEG_INFINITY;
        let mut choice = 7;
        let mut vals = vec![0; self.layout.fields.len()];
        for c in cells(allow) {
            let mut score = 0f32;
            for mirror in [false, true] {
                for &j in &self.used {
                    let field = self.layout.fields[j];
                    vals[j] = if mirror { field.mirror() } else { field }.read(&self.v, c) as usize;
                }
                score += self
                    .tables
                    .iter()
                    .map(|(a, t)| t[a.iter().fold(0, |x, &i| x * 4 + vals[i])])
                    .sum::<f32>();
            }
            if score > best || (score == best && c % 8 < choice) {
                choice = c % 8;
                best = score
            }
        }
        assert!(choice < 7);
        choice
    }
}
pub(super) fn serve(g: &Graph) -> Res<()> {
    let mut base = Base::load(g);
    for x in io::stdin().lock().lines() {
        println!("{}", base.decide(&x?));
    }
    Ok(())
}
