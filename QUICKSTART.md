# Plural checks for CLDR 48 and 49

Use this kit to check how software selects word forms for quantities and ordinal positions. It covers ordinary numeric inputs including visible decimal places. It checks categories such as one, few and other, not translations. The fixtures come from the explicit locale entries in Unicode CLDR 48.0.0 and 49.0.0 under the included data/LICENSE.

## Start a new suite

Run `node -p process.versions.cldr` to see your runtime's data version. Use the version your application expects. No package installation or network access is required for Node.

```sh
node run.cjs 48 --robust
node run.cjs 49 --robust
```

These two targets differ. A CLDR 48 runtime is expected to disagree with 49 on several entries. Use one target in CI. Exit 0 means all checked entries match. Exit 1 signals a mismatch, no available entries, or an unsupported entry with --strict. Exit 2 signals invalid command options. Review unsupported entries separately. The built-in selector uses normal Intl locale lookup, so aliases can resolve to another locale. Even full Node builds can lack the und entry.

The recommended 29 inputs distinguish all different functions, exercise each reachable category per function and catch every output-changing edit in the tested single-omission model. The model removes a single OR alternative or one condition inside a conjunction and evaluates categories in file order. It does not cover arbitrary mistakes, rounding, every possible decimal, compact exponents or language fallback.

Omit --robust for a fast 16-input identification and category check. Use --all to try one representative for every distinct unmodified output vector. That mode can miss omissions that --robust catches. Use both when comparing engines.

## Already exercising the published CLDR examples

Use supplement.json or v49/supplement.json. The four decimal strings 2.12, 3.00, 12.01 and 5.011 fill the omission gaps when added to all listed ordinary examples, including every value in each finite range at the precision shown. The tests map gives expected categories for 39 checks across 17 locales. Also test 0.011 for the known leading-zero regression in Python Babel.

## Use another runtime

Open fixture.json for 48 or v49/fixture.json for 49. For each functions entry and each of its names, split the name at the slash into type and locale. For every index j, supply representatives[j] as a decimal string with exactly the given precision. Compare the resulting category with values[j]. Never parse 1.0 through an API that silently removes the trailing zero.

For a custom synchronous Node application, adapt this snippet.

```js
const check = require('./run.cjs');
const result = check({
  version: '49',
  robust: true,
  select: (locale, type, decimalText) => app.select(locale, type, decimalText),
  supports: (locale, type) => app.supports(locale, type)
});
console.log(result);
if (!result.rows || result.mismatches.length) process.exitCode = 1;
```

The optional supports callback should return false only when a row cannot be checked. Run `node test_runner.cjs` for local harness tests. Python users can run `python3 babel_check.py` with Babel 2.19.0 against release 49. On that unpatched version the two documented leading-zero mismatches are expected. The Python script uses the full representative suite and reports the 16-input subset separately.

The [full repository](https://github.com/scottleibrand/cldr-plural-probes) contains the derivations, solver-independent verifiers and raw comparison records. This portable subset includes no third-party patch or Python dependencies.

## Very small and high-precision values in make-plural

The optional category.cjs wrapper for make-plural 8.2.0 takes a plural function, the amount and an optional boolean for ordinal. For example, `require('./category.cjs')(require('make-plural').bs, '0.0000001')` returns one. Use the category to choose a word form. Always display the original value. The wrapper internally substitutes a shorter input with the same CLDR 48/49 rule outcomes, so its internal numeric key must never be used for calculations or shown. Prefer signed plain decimal strings with explicit visible places. Number inputs use shortest round-tripping spelling. Do not use compact notation or already-rounded unsafe integer Numbers.
