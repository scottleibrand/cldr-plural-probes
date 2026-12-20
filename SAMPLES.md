# Four extra examples for CLDR-based test suites

If you already test the ordinary examples in each CLDR plural-rule entry, add **2.12, 3.00, 12.01 and 5.011**. Preserve the printed places. [Expected answers](supplement.json) restrict the new checks to 39 useful input and locale combinations across 17 cardinal entries. [CLDR 49](v49/supplement.json) agrees with 48. For a new suite use [the 29-input fixture](OMISSIONS.md), which also includes 0.011 for the known Babel problem.

The sample audit evaluates all ordinary numbers explicitly listed after @integer and @decimal for each locale and type, expanding finite ranges at the printed precision. It excludes ellipses and compact exponent examples. It is a comparison against published sample data, not a claim about any organization's complete tests. Every sample matched its stated category.

| CLDR | Existing checks | 29 per entry | Effective single omissions by entry | Missed by existing checks | Missed after supplement |
|---|---:|---:|---:|---:|---:|
| 48 |14,825|9,628|694|35|0|
| 49 |14,991|9,686|715|35|0|

Counting each identical rule table once instead of once per locale leaves 19 distinct edits undetected in both releases. A missed edit means the tests still pass after we deliberately change an answer by removing one condition or alternative. It does not indicate a mistake in CLDR. See [the model](OMISSIONS.md) and raw [48](sample-audit.json) and [49](v49/sample-audit.json) gaps.

## A short minimality argument

Four missed edits delete the requirement of no visible fractional digits from the following clauses. To detect them, the integer part of a new example must fall into the indicated set. These are necessary conditions. Other predicates can also matter.

| Locale and label | Required integer part | Witness |
|---|---|---|
| Slovenian two | ends in 02 modulo 100 | 2.12 |
| Lower Sorbian few | ends in 03 or 04 modulo 100 | 3.00 |
| Polish many | ends in 12, 13 or 14 modulo 100 | 12.01 |
| Polish many | last digit 5 through 9 | 5.011 |

The sets are disjoint. No one number catches two of these four errors. At least four new inputs are necessary, and the supplied four detect all 35 misses. The minimum concerns distinct additional inputs. The number of individual calls is not claimed minimal.

## Replay

```sh
python3 sample_check.py
python3 supplement.py
node check_supplement.cjs
python3 check_supplement.py  # optional, Babel 2.19.0
```

The first two use the standard library. Use `/usr/bin/python3 supplement.py --generate` with SciPy to rerun the optimization. Node with CLDR 48 passed all 39. Babel with CLDR 49 passed 37, skipping the two sh calls without alias expansion. The specific Babel error at 0.011 is outside this four-example guarantee.
