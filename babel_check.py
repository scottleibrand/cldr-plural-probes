"""Compare Python Babel's loaded locale rules with pinned CLDR 49."""

import json
from decimal import Decimal

import babel
from babel.core import Locale, UnknownLocaleError, get_cldr_version


def check():
    data = json.load(open("v49/decimal-quotient.json"))
    probes = json.load(open("v49/decimal-probes.json"))["both-combined"]["counts"]
    out = dict(
        babel=babel.__version__,
        cldr=str(get_cldr_version()),
        calls=0,
        rows=0,
        unsupported=[],
        resolved={},
        mismatches=[],
    )
    for f in data["functions"]:
        for name in f["names"]:
            kind, locale = name.split("/")
            try:
                loc = Locale.parse(locale, sep="-", resolve_likely_subtags=False)
            except (UnknownLocaleError, ValueError):
                out["unsupported"].append(name)
                continue
            if str(loc).replace("_", "-") != locale:
                out["resolved"][name] = str(loc)
            selector = loc.plural_form if kind == "cardinal" else loc.ordinal_form
            errors = []
            out["rows"] += 1
            for text, want in zip(data["representatives"], f["values"]):
                got = selector(Decimal(text))
                out["calls"] += 1
                if got != want:
                    errors.append([text, want, got])
            if errors:
                out["mismatches"].append(
                    dict(
                        name=name,
                        count=len(errors),
                        examples=errors[:3],
                        probeErrors=[e for e in errors if e[0] in probes],
                    )
                )
    return out


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result["mismatches"]))
