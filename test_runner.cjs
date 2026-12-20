const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const check = require('./run.cjs');
const oracle = require('./fixture.json');
const values = new Map();
for (const {names,values:labels} of oracle.functions) {
  for (const key of names) {
    values.set(key,new Map(oracle.representatives.map((s,i)=>[s,labels[i]])));
  }
}
const select = (locale,type,s) => values.get(type+'/'+locale).get(s);
const passing = check({version:'48', robust:true, select});
assert.equal(passing.calls, 332*29);
assert.deepEqual(passing.mismatches,[]);
const faulty = check({robust:true, select:(locale,type,s)=>
  locale==='lv' && type==='cardinal' && s==='0.011' ? 'zero' : select(locale,type,s)});
assert.deepEqual(faulty.mismatches,[{name:'cardinal/lv', count:1,
  examples:[{input:'0.011',expected:'one',actual:'zero'}]}]);
const partial = check({robust:true,select,supports:l=>l!=='und'});
assert.equal(partial.unsupported.length,2);
assert.equal(partial.calls,330*29);
const bad = spawnSync(process.execPath,[require.resolve('./run.cjs'),'48','--robst']);
assert.equal(bad.status,2);
assert.throws(()=>check({version:'47'}));
assert.throws(()=>check({exhaustive:true,robust:true}));
console.log('Custom selector, injected regression, unsupported rows and invalid options passed.');
