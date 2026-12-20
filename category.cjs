/* CLDR 48/49 standard notation only. Never return the surrogate to the UI. */
const normalize = require('./normalize.cjs');

function category(pluralRule, amount, ordinal = false) {
  if (typeof pluralRule !== 'function' || typeof ordinal !== 'boolean') {
    throw new TypeError('Expected a make-plural rule and an optional boolean');
  }
  // Small integers have an unambiguous plain decimal spelling.
  const key = typeof amount === 'number' && Number.isInteger(amount) && Math.abs(amount) <= 1000899
    ? Math.abs(amount)
    : normalize(amount);
  const result = pluralRule(key,ordinal);
  if (!['zero','one','two','few','many','other'].includes(result)) {
    throw new Error('Expected a CLDR category label');
  }
  return result;
}
module.exports = category;
