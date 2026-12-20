// Run in a fresh process. FormatJS's forced polyfill changes this process's Intl object.
const check = require('./run.cjs');
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const runtime = createRequire(path.resolve(process.argv[2], 'package.json'));
const formatDir = path.dirname(runtime.resolve('@formatjs/intl-pluralrules'));
const plural = runtime('make-plural');
const key = locale => locale.replaceAll('-','_');
const options = {
  version:'49',
  supports: locale => Object.hasOwn(plural,key(locale)),
  select: (locale, type, s) => plural[key(locale)](s,type==='ordinal')
};
function run(opts) {
  const out = {};
  for (const [label,flags] of [['compact',{}],['robust',{robust:true}],['representatives',{exhaustive:true}]]) {
    out[label] = check({...opts,...flags});
  }
  return out;
}
const result = {makePlural:run(options)};
runtime('@formatjs/intl-pluralrules/polyfill-force.js');
for (const name of fs.readdirSync(path.join(formatDir,'locale-data')).sort()) {
  if (name.endsWith('.js')) runtime('@formatjs/intl-pluralrules/locale-data/'+name);
}
result.formatJS = run({version:'49'});
for (const values of Object.values(result.formatJS)) values.runtime='FormatJS';
console.log(JSON.stringify(result,null,2));
