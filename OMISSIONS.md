# A 29-input translation regression suite

**Recommended for code that selects plural forms.** From this directory run `node run.cjs 48 --robust` or `node run.cjs 49 --robust` with the CLDR version you expect. The command reports mismatches and unavailable entries separately. Use [fixture.json](fixture.json) for 48 or [v49/fixture.json](v49/fixture.json) for 49 in other languages. Each functions entry lists locale/type keys grouped by identical behavior. Its values align with the top-level representatives, which are decimal **strings**. Preserve their precision. Include the [Unicode license](data/LICENSE) with the data.

The same 29 inputs work for both releases. Each suite distinguishes every distinct ordinary decimal rule and exercises every reachable category, including across counts and positions. It also catches every output-changing single omission in the model below. For instance, deleting the English ordinal exception for 13 makes it follow 3. The sixteen-input identification set misses that change.

| CLDR | Candidate single edits | Behavior changes | Detected by 16 | Detected by 29 |
|---|---:|---:|---:|---:|
|48|358|328|274|328|
|49|364|337|282|337|

These are counts of scripted edits, not frequencies of errors in actual code. Node 24.22.3 with ICU 78.3 matched [9,570 selections](robust-node.json) across 330 supported CLDR 48 entries. The two und rows were unavailable.

## Fault model

Deduplicate identical ordered rule tables after stripping samples. For each explicit category (excluding fallback other), remove one OR alternative, including the only alternative, or remove one condition in an AND term with at least two conditions. Evaluate categories in file order, first match wins. An implementation with another priority order may exhibit different effects if the edit introduces overlap. Count edits separately even when consequences coincide. This does not test altered constants, multiple edits, formatting mistakes in general, arbitrary engine faults or translated wording.

The [decimal reduction](DECIMALS.md) preserves every literal. We use the full product of integer and fraction truth patterns, since original output classes may hide an omission. The change set of an edit is the symmetric difference of old and new predicate values outside earlier categories. A zero mask means no output change in this domain. The independent [scalar replay](direct.py) constructs each edited table and evaluates decimal strings directly. It confirms both detection counts and every expected fixture label.

## Why 29

Retain all sixteen probes and it costs fifteen more to catch all omissions, yielding 31. Starting again with all three obligations gives 29. A packing of 29 targets with pairwise disjoint witness sets proves the minimum even without requiring the known Babel regression. A different optimum includes 0.011 at no extra cost. See pure.json for the unrestricted certificate and joint.json for the regression-preserving certificate. Numbers index rule groups. Four-element targets identify the example locale, category, zero-based alternative and condition index or "all". The same files under v49/ cover release 49.

```sh
python3 omissions.py
python3 portfolio.py
python3 direct.py
node run.cjs 48 --robust
```

To rebuild instead, run `/usr/bin/python3 omissions.py --generate` then `/usr/bin/python3 portfolio.py --generate` with NumPy and SciPy. The verification commands do not require either package.
