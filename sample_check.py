"""Expand explicit ordinary examples, including each finite range at printed precision."""

import json
from pathlib import Path

from direct import outcome, variants


def samples(raw):
    for clause in raw.split("@")[1:]:
        kind, rest = clause.strip().split(" ", 1)
        assert kind in ("integer", "decimal")
        for item in rest.split(","):
            t = item.strip()
            if t == "…" or "c" in t or "e" in t:
                continue
            if "~" not in t:
                yield t
                continue
            lo, hi = t.split("~")
            places = len(lo.partition(".")[2])
            assert places == len(hi.partition(".")[2])
            low, high = [int(s.replace(".", "")) for s in (lo, hi)]
            assert low <= high
            for n in range(low, high + 1):
                text = str(n).zfill(places + 1)
                yield text[:-places] + "." + text[-places:] if places else text


def analyze(root):
    fixture = json.loads((root / "fixture.json").read_text())
    probes = fixture["representatives"]
    all_examples = {}
    tables = {}
    for kind, file in [("cardinal", "plurals"), ("ordinal", "ordinals")]:
        data = json.loads((root / "data" / (file + ".json")).read_text())[
            "supplemental"
        ]["plurals-type-" + kind]
        for name, row in data.items():
            key = kind + "/" + name
            table = [
                (
                    label.split("-")[-1],
                    [
                        term.split(" and ")
                        for term in value.split("@")[0].strip().split(" or ")
                    ],
                )
                for label, value in row.items()
                if not label.endswith("-other")
            ]
            examples = {}
            for label, raw in row.items():
                for s in samples(raw):
                    v = label.split("-")[-1]
                    assert outcome(table, s) == v, (key, s, label, outcome(table, s))
                    examples[s] = v
            all_examples[key] = examples
            tables[key] = table
    unique = {}
    failures = []
    total = effective = 0
    for name, table in tables.items():
        checks = all_examples[name]
        expected = [outcome(table, s) for s in probes]
        for i, mutant in enumerate(variants(table)):
            total += 1
            missed = all(outcome(mutant, s) == label for s, label in checks.items())
            witnesses = [
                s for s, lab in zip(probes, expected) if outcome(mutant, s) != lab
            ]
            if not witnesses:
                assert missed
                continue
            effective += 1
            k = (repr(table), i)
            unique[k] = unique.get(k, True) and missed
            if missed:
                failures.append(dict(name=name, variant=i, probes=witnesses))
    return dict(
        rows=len(all_examples),
        sample_calls=sum(map(len, all_examples.values())),
        distinct_inputs=len(set.union(*(set(ex) for ex in all_examples.values()))),
        robust_calls=len(probes) * len(tables),
        edits=total,
        effective_edits=effective,
        missed=len(failures),
        unique_effective=len(unique),
        unique_missed=sum(unique.values()),
        gaps=failures,
    )


if __name__ == "__main__":
    for root in (Path("."), Path("v49")):
        result = analyze(root)
        print({k: v for k, v in result.items() if k != "gaps"})
        print(sorted(set(m["name"] for m in result["gaps"])))
        (root / "sample-audit.json").write_text(json.dumps(result, indent=1) + "\n")
