"""Batch research guard. Exact replay only. No competitive promotion or shared API."""

from copy import deepcopy
from generate import out, load, digest, models, write
from permission_scores import pin


def record(h):
    q = load(out / "qualification.json")
    r = q["histories"][h]
    programs, refs = models()
    i, permission = r["nominee"]
    assert i in refs[h] and digest(programs[i]) == r["dependencies"]
    assert digest(programs) == pin["programs"] and pin == q["scope"]["source"]
    evidence = "solo" if h < 6 else "replica"
    fit = load(out.parents[1] / "consequences" / "results" / f"{evidence}.gz")[str(h)]
    return dict(
        history=h,
        qualification=q["scope"],
        permission=permission,
        entries=programs[i],
        prefix=i,
        revision=fit["pins"][len(programs[i])],
        source=fit["source"],
        result=r["private"],
        authorised=r["accepted"],
    )


def authority(original, request):
    if digest(request) != digest(original):
        return "requalify"
    return "permitted" if original["authorised"] else "retain incumbent"


if __name__ == "__main__":
    records = []
    for h in range(12):
        r = record(h)
        assert authority(r, r) == "retain incumbent"
        for key in r:
            alt = deepcopy(r)
            alt[key] = None
            assert authority(r, alt) == "requalify"
        for key in r["qualification"]:
            alt = deepcopy(r)
            alt["qualification"][key] = None
            assert authority(r, alt) == "requalify"
        records.append(r)
    write(out / "scope.gz", records)
    print(len(records), "exact scopes and invalidations checked")
