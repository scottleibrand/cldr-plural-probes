# Keep plural selection exact for ordinary decimal text

[make-plural](https://github.com/eemeli/make-plural) 8.2.0 can accept a JavaScript number or a decimal string. The choice matters. In Bosnian the cardinal function returns other for the number 0.0000001 but one for the corresponding string. A Number becomes 1e-7 when stringified. In Afrikaans the string "1.0000000000000001" selects one because a numeric comparison rounds it to 1. The CLDR 49 rule selects other.

Use [category.cjs](category.cjs) with [normalize.cjs](normalize.cjs) for these cases. **Use only the returned category. Keep the original value for display, calculation and storage.** The adapter deliberately changes the numeric value while preserving the rule decisions.

```js
const { bs, af, en } = require('make-plural');
const category = require('./category.cjs');
category(bs, 0.0000001);               // one
category(af, '1.0000000000000001');   // other
category(en, '1.0');                  // other
category(en, 21, true);                // one (ordinal)
```

Accepts signed plain decimal strings, BigInts and finite Numbers, excluding unsafe integer Numbers. Pass strings for exact decimals. For Numbers we interpret their shortest round-tripping spelling in ordinary decimal form. A numeric 1.0 has already lost its trailing zero. Supply the precision actually displayed to readers, after any deliberate rounding. This is for CLDR 48/49 ordinary cardinal and ordinal rules, including the make-plural second-argument convention. Do not use for compact notation, currency formatting, arbitrary future rule sets or engines which first discard trailing zeros.

## Why it works

The visible integer part goes unchanged through six digits. Above that, take the last six digits and add a million when they would fall below 900. Direct integer predicates have all stabilized and every residue predicate is unchanged. Preserve zero, one and two visible places exactly. For longer fractions reduce the number of trailing zeros to at most two, retain the last two digits of the remaining fractional integer, and pad to three places. An ending 01 can accidentally manufacture the special fraction integer 1, so use 101 instead if required. Handle all-zero fractions separately.

This preserves each of the 131 atomic predicates in these releases. It gives at most seven integer digits and four fractional places. It does not make a faulty implementation correct in general. A given engine still has to work on the reduced inputs. For example, this adapter does not fix the independent Python Babel regression.

## Measurements

Node 24.22.3. Both make-plural 8.2.0 and FormatJS intl-pluralrules 8.0.0 passed all 185,704 representative calls and 9,686 robust checks on 334 entries against 49. [Results](engines.json). These libraries may share generated rules. A finite rule quotient alone cannot prove an implementation respects that quotient.

[Targeted checks](precision.json) selected boundary values deliberately. The numbers are counts of mismatches, not estimated prevalence. Very high precision may be beyond application expectations. No claim of upstream support for arbitrary decimal precision.

| Case | Calls | Raw differences | With adapter |
|---|---:|---:|---:|
|Small decimal strings|10,020|0|0|
|Same inputs as Numbers|10,020|556|0|
|Decimal strings just above one|2,672|840|0|
|Large decimal strings ending in .1|16,366|163|0|

[Adapted results](normalized.json). A separate [BigInt evaluator](test_normalize.cjs) compared atom membership before and after normalization on 5,812 inputs including long and boundary values. The wrapper matched 1,941,208 selections across the 334 entries. These are deterministic checks, not production traces. A short input can already be sufficient. Prefer plain strings without an adapter for ordinary precision that works on the target runtime.

## Reproduce from the research directory

```sh
npm ci --prefix js-runtime --ignore-scripts --no-audit --no-fund
node js_engines.cjs js-runtime
python3 precision.py js-runtime
python3 precision.py js-runtime --adapt
node test_normalize.cjs js-runtime
```

Use Node 24 with CommonJS support for loading ES modules. The FormatJS test runs in a separate process as its forced polyfill replaces Intl.PluralRules for the process. Only the project's scripts and JSON lock files are tracked. No external report was filed.
