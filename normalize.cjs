/* For CLDR 48/49 cardinal and ordinal selection only, never for display.
 * Return a short plain decimal with the same truth values for all rule atoms.
 * Strings preserve explicit precision. Numbers use shortest decimal spelling.
 * Do not pass explicit exponents, currency strings or compact notation.
 */
function normalize(source) {
  let text;
  if (typeof source === 'string') {
    text = source;
  } else if (typeof source === 'number' && Number.isFinite(source)) {
    if (Number.isInteger(source) && !Number.isSafeInteger(source)) {
      throw new RangeError('Supply a string or BigInt for large integers');
    }
    text = String(Math.abs(source));
    if (text.includes('e-')) {
      const [mantissa, power] = text.split('e-');
      text = '0.' + '0'.repeat(Number(power)-1) + mantissa.replace('.','');
    }
  } else if (typeof source === 'bigint') {
    text = String(source);
  } else {
    throw new TypeError('Expected a decimal string, finite number or BigInt');
  }
  if (!/^[+-]?[0-9]+(?:\.[0-9]+)?$/.test(text)) throw new TypeError('Expected plain decimal text');
  let [whole, frac] = text.replace(/^[+-]/,'').split('.');
  whole = whole.replace(/^0+(?=\d)/,'');
  // Direct integer tests stop at 899. A million is a common period above it.
  if (whole.length>6) {
    const last = Number(whole.slice(-6));
    whole = String(last<900 ? last+1000000 : last);
  }
  if (!frac) return whole;
  if (frac.length>2) {
    let end = frac.length;
    while (end && frac[end-1] === '0') end--;
    const t = frac.slice(0,end);
    if (!t) {
      frac='000';
    } else {
      const zeros = Math.min(frac.length-t.length,2);
      let tail = String(Number(t.slice(-2)));
      if (tail==='1' && !zeros && !/^0*1$/.test(t)) tail='101';
      frac = (tail+'0'.repeat(zeros)).padStart(3,'0');
    }
  }
  return whole+'.'+frac;
}
module.exports = normalize;
