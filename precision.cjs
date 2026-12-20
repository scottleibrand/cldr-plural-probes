const {createRequire} = require('node:module');
const {resolve} = require('node:path');
const runtime = createRequire(resolve(process.argv[2],'package.json'));
const rules = runtime('make-plural');
const category = require('./category.cjs');
const {inputs,keys,channel,adapt} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const actual = {};
for (const name of keys) {
  const [type,key] = name.split('/');
  const rule = rules[key.replaceAll('-','_')];
  actual[name] = inputs.map(s=>{
    const value = channel==='number'?Number(s):s;
    return adapt ? category(rule,value,type==='ordinal') : rule(value,type==='ordinal');
  });
}
console.log(JSON.stringify(actual));
