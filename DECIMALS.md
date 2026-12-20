# Decimal probes and a real translation regression

Use these as **strings**. English cardinal 1 selects one while 1.0 selects other with a visible decimal place. Many Number APIs lose that difference unless configured. These strings cover both cardinal and ordinal rules on ordinary decimal inputs. They exclude compact notation, scientific notation and plural ranges.

```json
["0","1","2","3","4","5","6","7","10","11","81","1000000","0.1","0.011","1.0","1.1"]
```

Run `node run.cjs 48` to compare Node's runtime to version 48, or `node run.cjs 49` for version 49. Append --all for every representative. Exit 1 signals disagreement. Unavailable locales are listed separately and are not tested. Check that list against deployment requirements. To test your own synchronous selector in Node, require run.cjs and call it with an object containing version (string), select (function of locale, type and decimal text), and optionally supports (function of locale and type). Inspect mismatches and unsupported in the returned object.

Node 24.22.3 (ICU 78.3, CLDR 48) agrees in [165,660 checks](decimal-intl.json). A deliberate [version mismatch](version-diff.json) using the sixteen examples flags Vietnamese and Galician counts plus Afrikaans, Bulgarian and Spanish ordinals. These are rule changes. Tajik is unavailable in this runtime. Do not interpret version differences as engine defects.

## Checking Python Babel

[Stock Babel 2.19.0](babel.json) reports CLDR 49. With exact Decimal inputs its Latvian and Prussian cardinal rules select zero at 0.011 where the data says one. The correct visible digit count is three. The coefficient has two digits. A previously open [Babel PR 1342](https://github.com/python-babel/babel/pull/1342) already describes this case. [PR 1489](https://github.com/python-babel/babel/pull/1489) also addresses leading zeros. This is an independent reproduction, not a discovery claim. The upstream master file at 1da47fd7743091d72161e03367aef4be1498d080 matched the installed plural.py.

Applying only the plural.py hunk from [the authors' PR 1342](upstream-1342.patch) to a separate copy cleared both failures in [178,476 checks](babel-patched.json) on 321 available rows. Thirteen entries were unavailable without alias resolution. The third-party patch is included for reproducibility under [Babel's license](BABEL-LICENSE). No upstream changes were made.

The original optimal set included 0.2 and missed the bug. Selecting a different optimum that uses 0.011 instead keeps all guarantees and catches it. This is a regression case used to tune the set. Arbitrary incorrect implementations can still match all probes. The stronger --all run is useful when changing engines.

```sh
work=$(mktemp -d)
uv pip install --python /usr/bin/python3 --target "$work/base" Babel==2.19.0
PYTHONPATH="$work/base" /usr/bin/python3 babel_check.py > babel.json  # expected exit 1
cp -r "$work/base" "$work/fixed"
git -C "$work/fixed" apply --include=babel/plural.py "$PWD/upstream-1342.patch"
PYTHONPATH="$work/fixed" /usr/bin/python3 babel_check.py > babel-patched.json
```

## Proof and independent verification

All finite decimal strings in the stated domain reduce to a finite set. The integer part has the same threshold and period as in the [integer proof](README.md). If the fractional part is nonzero, n and all its integer moduli are nonintegral. In this data, CLDR equality lists contain integers only, so membership then fails and negated membership succeeds. The i tests still use the integer part.

The only tests on visible length v compare to at most two. For length three or greater and a nonzero fraction write the fractional integer as f = t × 10^z where t has no trailing zeros. Every modular test on f and t has modulus dividing 100. Direct tests only ask if t is zero or f equals zero or one. Reduce z to min(z,2) and t to its positive residue modulo 100. If t ends in 01 but exceeds one and z is zero, use 101 to avoid manufacturing f = 1. Pad on the left to at least three visible digits. The result needs at most four decimal places and preserves all the listed predicates. Zero fractions retain only the three length classes and the no-decimal case. This argument does not cover arbitrary future rules. Both implementations check the structural bounds.

The generator refines integer classes in NumPy and uses the residue construction. The standard-library verifier independently splits the integer line at changes of long-period predicates, handles the remaining periods by enumerating up to 1000 consecutive integers in each segment, and tries every fraction through four visible places. Both obtain 190 integer and 35 fractional truth patterns. Their Cartesian product collapses to 502 output vectors across 62 distinct functions in 48, and 556 across 65 in 49. For each representative the verifier checks the expected output for every explicitly named rule.

| Ordinary decimal task | Cardinal | Ordinal | Both together |
|---|---:|---:|---:|
| Distinguish all functions |10|8|15|
| Exercise all labels per function |10|9|12|
| Both obligations |13|10|16|

For a short lower bound on sixteen, require the following pairs to disagree somewhere and single labels to appear. C and O denote cardinal and ordinal. The checker verifies that no one input can satisfy two rows, even outside the proposed set.

| Example | Obligation |
|---|---|
|0|C af versus C ak|
|1|C ast versus C bm|
|2|C he two|
|3|O ca versus O kok|
|4|O as few|
|5|C af versus O hu|
|6|O gu versus O kok|
|7|O mk many|
|10|O as versus O or|
|11|C mt many|
|81|C kw many|
|1000000|C af versus C es|
|0.1|C ak versus C si|
|0.011|C am versus C si|
|1.0|C af versus C ast|
|1.1|C am versus C ff|

```sh
/usr/bin/python3 decimals.py
/usr/bin/python3 solve.py --decimal
(cd v49 && /usr/bin/python3 ../decimals.py && /usr/bin/python3 ../solve.py --decimal)
python3 verify_decimal.py
```
