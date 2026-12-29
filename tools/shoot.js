const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '../game'), out = path.join(__dirname, 'shots/'); fs.mkdirSync(out, { recursive: true });
const mime = { '.html': 'text/html', '.css': 'text/css', '.woff2': 'font/woff2', '.js': 'text/javascript', '.json': 'application/json', '.mp3': 'audio/mpeg', '.webp': 'image/webp' };
module.exports = async (page_, fn, w = 1100, h = 620) => {
  const s = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }); const p = await b.newPage({ viewport: { width: w, height: h } });
  const seen = {}; p.on('console', m => { const t = m.text(); if ((m.type() === 'error' || m.type() === 'warning' || t.startsWith('>')) && !/GPU stall|GL Driver Message/.test(t)) { seen[t] = (seen[t] || 0) + 1; if (seen[t] < 3) console.log(m.type(), t.slice(0, 1800)); } }); p.on('pageerror', e => console.log('PAGEERR', e.message, (e.stack || '').slice(0, 600)));
  try { await p.goto(`http://localhost:${s.address().port}/${page_}`); await fn(p, async (n, q = 82) => { await p.screenshot({ path: out + n + '.jpg', type: 'jpeg', quality: q, timeout: 180000 }); }); } catch (e) { console.log('ERR', e.message.slice(0, 900)); }
  await b.close(); s.close();
};
