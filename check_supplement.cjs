const {tests} = require('./supplement.json');
const assert = require('node:assert/strict');
assert.deepEqual(tests, require('./v49/supplement.json').tests);
let calls = 0;
for (const [row, entries] of Object.entries(tests)) {
  const [type,locale] = row.split('/');
  assert.ok(Intl.PluralRules.supportedLocalesOf([locale]).length);
  for (const [s, expected] of Object.entries(entries)) {
    const places = s.split('.')[1].length;
    const p = new Intl.PluralRules(locale, {type,minimumFractionDigits:places,maximumFractionDigits:places});
    assert.equal(p.select(Number(s)),expected,row+' '+s);
    calls++;
  }
}
console.log(process.versions.cldr, calls, 'supplement checks passed');
