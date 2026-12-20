import json
from decimal import Decimal
from pathlib import Path

import babel
from babel.core import Locale, UnknownLocaleError

tests = json.loads(Path("v49/supplement.json").read_text())["tests"]
assert tests == json.loads(Path("supplement.json").read_text())["tests"]
calls = 0
skips = []
for key, entries in tests.items():
    kind, locale = key.split("/")
    try:
        loc = Locale.parse(locale, sep="-", resolve_likely_subtags=False)
    except UnknownLocaleError:
        skips.append(key)
        continue
    assert kind == "cardinal"
    for s, expected in entries.items():
        assert loc.plural_form(Decimal(s)) == expected, (key, s, expected)
        calls += 1
print("Babel", babel.__version__, calls, "passed, unavailable", skips)
