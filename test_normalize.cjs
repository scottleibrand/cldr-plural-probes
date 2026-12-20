const assert = require('node:assert/strict');
const normalize = require('./normalize.cjs');
const category = require('./category.cjs');
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');

for (const bad of [NaN,Infinity,null,'','1e-7','0..1','3.','+.0','-','4,23',9007199254740992]) {
  assert.throws(()=>normalize(bad));
}
for (const [s,expected] of [
  ['-0001.00','1.00'],['3.0','3.0'],['1.0000000000000001','1.001'],
  [0.0000001,'0.001'],[1.23e-7,'0.023'],[10000000000000000001n,'1000001'],
  ['0.000101','0.101'],['0.0001000','0.100'],['0.0000000','0.000'],
  ['00000000000000000002','2'],['99999999999999999999.12000','999999.1200'],
  ['0.'+'0'.repeat(100000)+'1','0.001']
]) assert.equal(normalize(s),expected);

const conditions = new Set();
const tables = [];
for (const root of ['.','v49']) {
  for (const [file,kind] of [['plurals','cardinal'],['ordinals','ordinal']]) {
    const data = JSON.parse(fs.readFileSync(path.join(__dirname,root,'data',file+'.json'),'utf8'));
    const mapped = data.supplemental['plurals-type-'+kind];
    for (const [locale,t] of Object.entries(mapped)) {
      const table = [];
      for (const [category,text] of Object.entries(t)) {
        const expr = text.split('@')[0].trim();
        if (expr) {
          const terms = expr.split(' or ').map(term => term.split(' and '));
          for (const a of terms.flat()) conditions.add(a);
          table.push([category.split('-').at(-1),terms]);
        }
      }
      if (root==='v49') tables.push([locale,kind,table]);
    }
  }
}

const parsed = [...conditions].map(atom => {
  const [,v,m,op,list] = /^([niveft])(?: % (\d+))? (!?=) (.+)$/.exec(atom);
  const spans = list.split(',').map(part=>part.split('..').map(BigInt));
  return [atom,v,m?BigInt(m):0n,op,spans];
});

function truth(s) {
  const [i,d=''] = s.replace(/^[+-]/,'').split('.');
  const args = {i:BigInt(i),n:BigInt(i),v:BigInt(d.length),e:0n,f:BigInt(d),t:BigInt(d.replace(/0+$/,''))};
  const result = {};
  for (const [key,v,m,op,spans] of parsed) {
    const value = m ? args[v]%m : args[v];
    const hit = (v!=='n'||args.f===0n) && spans.some(r=>r[0]<=value && value<=r.at(-1));
    result[key] = hit === (op==='=');
  }
  return result;
}

let state=7109;
const next=()=>state=(Math.imul(state,1664525)+1013904223)>>>0;
const digits=k=>Array.from({length:k},()=>String(next()%10)).join('');
const values=new Set(require('./v49/decimal-quotient.json').representatives);
for(let i=0;i<2200;i++){
  const whole = [String(next()%901),digits(1+next()%100),digits(25)+'000001'][i%3];
  const frac='0'.repeat(next()%22)+digits(1+next()%34)+'0'.repeat(next()%14);
  values.add(whole+'.'+frac);
}
for (const i of ['0','1','2','899','900','1000000','1000900','9'.repeat(120)]) {
  for (let f=0;f<100;f++) for (const z of [0,1,2,6]) {
    values.add(i+'.000'+f+'0'.repeat(z));
  }
}
let calls=0;
const rules = process.argv[2] && createRequire(path.resolve(process.argv[2],'package.json'))('make-plural');
for (const text of values) {
  const small = normalize(text);
  assert.equal(small,normalize(small));
  const want = truth(text);
  assert.deepEqual(truth(small),want,text);
  if (!rules) continue;
  for (const [locale,kind,table] of tables) {
    const hit = table.find(([,terms])=>terms.some(term=>term.every(key=>want[key])));
    const label = hit ? hit[0] : 'other';
    const got = category(rules[locale.replaceAll('-','_')],text,kind==='ordinal');
    assert.equal(got,label,locale+' '+kind+' '+text+' => '+small);
    calls++;
  }
}
console.log(JSON.stringify({inputs:values.size,conditions:conditions.size,makePluralCalls:calls}));

assert.throws(()=>category(x=>x,'123'));
assert.throws(()=>category(null,'3'));
assert.throws(()=>category(()=> 'one', 3,'yes'));
assert.equal(category((n,ord)=>ord && n===5?'few':'other',-5,true),'few');
