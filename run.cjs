/* Use as a command or pass your own (locale, type, decimalString) => category. */
const path = require('node:path');

function check({version = '48', exhaustive = false, robust = false, select, supports} = {}) {
  if (!['48', '49'].includes(version)) throw Error('Choose 48 or 49');
  const root = version === '49' ? path.join(__dirname, 'v49') : __dirname;
  if (exhaustive && robust) throw Error('Choose a single mode');
  const {representatives, functions} = require(path.join(root, robust ? 'fixture.json' : 'decimal-quotient.json'));
  const probes = exhaustive || robust ? representatives : require(path.join(root, 'decimal-probes.json'))['both-combined'].counts;
  const cache = new Map();
  const intl = !select;
  if (intl) {
    supports = locale => Intl.PluralRules.supportedLocalesOf([locale], {localeMatcher:'lookup'}).length !== 0;
    select = (locale,type,s) => {
      const digits = s.includes('.') ? s.split('.')[1].length : 0;
      const key = [locale,type,digits].join('/');
      if (!cache.has(key)) cache.set(key,new Intl.PluralRules(locale,{type,localeMatcher:'lookup',
        minimumFractionDigits:digits, maximumFractionDigits:digits}));
      return cache.get(key).select(Number(s));
    };
  }
  const unsupported = [], mismatches = [];
  let calls = 0, rows = 0;
  const indices = probes.map(s => representatives.indexOf(s));
  for (const {names, values} of functions) {
    for (const name of names) {
      const [type,locale] = name.split('/');
      if (supports && !supports(locale,type)) {
        unsupported.push(name);
        continue;
      }
      rows++;
      const errors = [];
      for (const i of indices) {
        if (i<0) throw Error('Absent probe');
        const s = representatives[i];
        const actual = select(locale,type,s);
        calls++;
        if (actual!==values[i]) errors.push({input:s,expected:values[i],actual});
      }
      if (errors.length) mismatches.push({name,count:errors.length,examples:errors.slice(0,4)});
    }
  }
  return {target:version,runtime:intl ? process.versions.cldr : 'custom',rows,calls,
          inputs:probes.length,unsupported,mismatches};
}

module.exports = check;
if (require.main===module) {
  const [version, ...flags] = process.argv.slice(2);
  if (!['48','49'].includes(version) ||
      flags.some(s => !['--all','--robust','--strict'].includes(s)) ||
      (flags.includes('--all') && flags.includes('--robust'))) {
    console.error('Usage: node run.cjs 48|49 [--robust|--all] [--strict]');
    process.exitCode = 2;
  } else {
    const result = check({version,exhaustive:flags.includes('--all'),robust:flags.includes('--robust')});
    console.log(JSON.stringify(result,null,2));
    if (!result.rows || result.mismatches.length ||
        (flags.includes('--strict') && result.unsupported.length)) process.exitCode = 1;
  }
}
