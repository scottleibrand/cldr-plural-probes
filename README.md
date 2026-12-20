# Plural-rule probes for translation software

[Precision-safe selection for JavaScript decimal strings](PRECISION.md)

[Download the portable kit](plural-checks.zip) · [Quick start](QUICKSTART.md)

[Already using CLDR samples? Four extra inputs close the modeled gaps.](SAMPLES.md)

[Recommended 29-input regression suite and portable fixtures](OMISSIONS.md)

[Sixteen ordinary decimal probes, ready-to-run checks, proof and Babel regression](DECIMALS.md)

## Whole-number results

A language can use different forms for counts (cardinals) and positions (ordinals). Unicode CLDR rules often test residues of a number. We group inputs that give identical test results, then use those groups to find a smallest set of examples. This section covers ordinary nonnegative integers written without decimal places or a compact exponent. The target is the category label, not the wording or translated text.

**CLDR 48.0.0.** A common test vector of 0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 81, and 1,000,000 distinguishes all 51 different functions among 332 explicitly listed locale/type entries. It also exercises every category each function can produce on these inputs. The compact set detects replacement of one listed integer rule by a different listed integer rule. Arbitrary implementation errors can pass. A locale with distinct fractional behavior can agree on every integer.

Sources in data/ are [unicode-org/cldr-json 48.0.0](https://github.com/unicode-org/cldr-json/tree/48.0.0/cldr-json/cldr-core/supplemental) under the included Unicode license. Git blob IDs are 54e13eabc71d3897a0fd90fab1196c1ff284c26c for plurals.json and 6688e999134b745e7c317a70d6342edfe815e507 for ordinals.json. The extraction uses the supplemental rules, no inheritance expansion or sample lists.

## Two versions and an independently checked minimum

[CLDR 49.0.0](https://github.com/unicode-org/cldr-json/tree/49.0.0/cldr-json/cldr-core/supplemental) adds two entries and changes some rules. The same twelve probes work on its 334 rows and 54 different integer functions. See [v49 data](v49/data/), Git blob IDs 09ae04d9d223daa961cd663411e611d83410b2c3 and 72c32d0069e835e4cd87bee79d8c778aafe09e3d. The 48 and 49 results are each certified separately.

| Task | Cardinal only | Ordinal only | Joint, including cross-type distinctions |
|---|---:|---:|---:|
| Distinguish functions |7|8|11|
| Hit every reachable label of each |9|9|11|
| Both obligations |9|10|12|

For ordinary integers the operands n and i equal the count. The remaining operands used here equal zero. All direct tests stabilize at 900 and every modulus divides one million. Thus [0,1000899] suffices. Derivation groups counts by their full output vectors, leaving 130 distinct input classes. Each representative is the smallest count in its class. For example, the cardinal rules for Afrikaans and Catalan agree below a million but split there, as do Akan and French. All inputs from 0 through 100000 leave precisely these two function pairs unresolved.

Each target is a pair of functions to distinguish or a label to elicit. Each candidate count covers its satisfied targets. Throw out any target whose candidate set includes that of another retained target. Solve the remaining binary covering problem. The saved packing lists targets with pairwise disjoint sets of witnesses. In the combined twelve-count result this gives a lower bound of twelve. Only the seven-count cardinal distinction needs an additional small case split. The verifier rebuilds the partition from the source using exact bit masks and a different parser. It checks the vectors, upper bounds and lower bounds without a solver.

Run from this folder. Python 3.13 with NumPy and SciPy is used only for derivation and optimization. The verifier uses the standard library.

```sh
/usr/bin/python3 derive.py
/usr/bin/python3 solve.py
(cd v49 && /usr/bin/python3 ../derive.py && /usr/bin/python3 ../solve.py)
python3 certify.py
node intl.cjs > intl.json
```

[Node 24 with ICU 78.3](intl.json) matched 42,900 representative calls for CLDR 48, with two unsupported und entries excluded and seven remappings reported. Runtime sampling does not prove agreement for untested inputs.

## Methods and licensing

[Minimum test sets for CLDR plural rules](methods.pdf) · [LaTeX](methods.tex)

OpenAI Codex generated the analysis, code and documentation. The project code and note are under the [MIT license](LICENSE). CLDR data and derived fixtures carry the [Unicode license](data/LICENSE). The [Babel license](BABEL-LICENSE) accompanies the upstream patch. Please retain these notices when redistributing the corresponding files.
