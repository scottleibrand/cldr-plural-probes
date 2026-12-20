// Compare only explicit data rows. Do not silently replace unsupported locales.
const data = require('./quotient.json');
const probes = require('./probes.json')['both-combined'].counts;
const mismatches = [], unsupported = [], resolved = {};
let checked = 0, calls = 0;
for (const {names, values} of data.functions) {
  for (const key of names) {
    const [type, locale] = key.split('/');
    if (!Intl.PluralRules.supportedLocalesOf([locale], {localeMatcher:'lookup'}).length) {
      unsupported.push(key);
      continue;
    }
    const pr = new Intl.PluralRules(locale,{type,localeMatcher:'lookup'});
    if (pr.resolvedOptions().locale !== locale) resolved[key] = pr.resolvedOptions().locale;
    checked++;
    const errors = [];
    data.representatives.forEach((n,i) => {
      const got = pr.select(n);
      calls++;
      if (got !== values[i]) errors.push([n,values[i],got]);
    });
    if (errors.length) mismatches.push({key, count:errors.length,
      probeErrors:errors.filter(([n])=>probes.includes(n)),first:errors[0]});
  }
}
console.log(JSON.stringify({node:process.versions.node,icu:process.versions.icu,
  cldr:process.versions.cldr,checked,calls,unsupported,resolved,mismatches},null,2));
if (mismatches.length) process.exitCode = 1;
