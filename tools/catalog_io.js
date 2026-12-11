/* data/catalog.js ↔ JSON 변환
   node tools/catalog_io.js export <out.json>
   node tools/catalog_io.js import <in.json>   (data/catalog.js 머리 주석은 유지) */
const fs = require('fs'), path = require('path');
const CAT = path.join(__dirname, '..', 'data', 'catalog.js');
const [, , cmd, file] = process.argv;

const s = v => /\n/.test(v) ? '`' + v.replace(/\\/g, '\\\\').replace(/`/g, '\\`').replace(/\$\{/g, '\\${') + '`' : "'" + v.replace(/\\/g, '\\\\').replace(/'/g, "\\'") + "'";
function ser(v, ind) {
  const p = '  '.repeat(ind);
  if (typeof v === 'string') return s(v);
  if (v === null) return 'null';
  if (typeof v === 'boolean' || typeof v === 'number') return String(v);
  if (Array.isArray(v)) {
    if (!v.length) return '[]';
    if (v.every(x => typeof x === 'string')) return '[' + v.map(s).join(', ') + ']';
    return '[\n' + v.map(x => p + '  ' + ser(x, ind + 1)).join(',\n') + '\n' + p + ']';
  }
  const ks = Object.keys(v).filter(k => !(Array.isArray(v[k]) && !v[k].length) && v[k] !== '' || ['kp', 'name', 'sections'].includes(k));
  return '{ ' + ks.map(k => (/^[a-z]\w*$/i.test(k) ? k : s(k)) + ': ' + ser(v[k], ind + 1)).join(',\n' + p + '  ') + ' }';
}

if (cmd === 'export') {
  global.window = {}; require(CAT);
  fs.writeFileSync(file, JSON.stringify(window.GUIDE, null, 1));
  console.log('exported', file);
} else if (cmd === 'import') {
  const G = JSON.parse(fs.readFileSync(file, 'utf8'));
  const head = fs.readFileSync(CAT, 'utf8').split('window.GUIDE')[0];
  fs.writeFileSync(CAT, head + 'window.GUIDE = ' + ser({ companies: G.companies, appendix: G.appendix, common: G.common, brands: G.brands }, 0) + ';\n');
  console.log('imported', file);
} else console.log('usage: node tools/catalog_io.js export|import <file.json>');
