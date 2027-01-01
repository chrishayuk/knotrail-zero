    // Each half contains one net (B-A) total per truth-table row.
    // This consumer replaces exact-fit matching only. Never rank using the screen.
    if !matches!(policy,Policy::Teach|Policy::Apply|Policy::Order|Policy::Fresh|Policy::Random)
        || e.inputs.len()!=16 || e.inputs[..8]!=e.inputs[8..] || !e.shared {
        return Err("wrong game trial".into());
    }
    let mut best=0;
    let mut winner=None;
    let mut executed=0;
    let mut trials=vec![];
    let mut work=0;
    for &key in order.iter().take(limit) {
        let r=rule(key);
        let instructions=r.map_or(&[][..],|v|v.instructions.as_slice());
        let mut w=SAME;
        for &operation in instructions {
            w=apply(operation,w);
            executed+=1;
        }
        if instructions.is_empty(){w=catalogue[key]}
        if w!=catalogue[key]{return Err("mismatched wiring".into())}
        let score=credit(e,baseline,w,0)?;
        work+=8;
        if score>best {best=score;winner=Some((key,w));}
        trials.push(json!({"key":key,"wiring":w,"gain":score,"executed":instructions.len()}));
    }
    let mut chosen=None;
    let mut screen=None;
    if let Some((_,w))=winner {
        let check=credit(e,baseline,w,8)?;
        work+=8;
        screen=Some(check);
        if check>0 {chosen=Some(w);}
    }
    Ok((chosen,json!({"selected":chosen,"nominee":winner,"screen":screen,
      "rank":order,"work":work,"executed":executed,"trials":trials})))
}

fn credit(e:&Episode,prior:&[i64],w:Wiring,start:usize)->Result<i64>{
    let mut gain=0;
    for j in start..start+8{
        let hit=compute(&e.vocabulary,apply(w,e.inputs[j]))?;
        gain+=(hit-prior[j])*e.labels[j];
    }
    Ok(gain)
}
