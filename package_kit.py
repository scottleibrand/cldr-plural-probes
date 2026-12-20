"""Deterministic portable bundle. Build from the plurals directory."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

common = [
    "LICENSE",
    "data/LICENSE",
    "QUICKSTART.md",
    "category.cjs",
    "normalize.cjs",
    "test_runner.cjs",
    "run.cjs",
    "babel_check.py",
    "check_supplement.cjs",
    "check_supplement.py",
]
versioned = [
    "fixture.json",
    "decimal-quotient.json",
    "decimal-probes.json",
    "supplement.json",
]
files = common + versioned + ["v49/" + f for f in versioned]
with ZipFile("plural-checks.zip", "w") as archive:
    for name in sorted(files):
        entry = ZipInfo("plural-checks/" + name, (2026, 12, 19, 0, 0, 0))
        entry.external_attr = 0o100644 << 16
        archive.writestr(
            entry, Path(name).read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9
        )
