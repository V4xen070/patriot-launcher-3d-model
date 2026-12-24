// node render.mjs <клип> <камера.json> <папка> <a:b:шаг> <подкадры>   кадры выхода, OUTFPS 30 или 60   (NODE_PATH с playwright, THREE=папка three, WEB=cache/web, MODEL=glb с текстурами)
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , clip, camf, out, rng, sub = '1'] = process.argv, E = process.env, D = import.meta.dirname; fs.mkdirSync(out, { recursive: true });
const cam = JSON.parse(fs.readFileSync(camf)), mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => {
  if (q.method === 'POST') { const b = []; q.on('data', c => b.push(c)); q.on('end', () => { fs.writeFileSync(path.join(out, path.basename(q.url)), Buffer.concat(b)); r.end(); }); return; }
  const u = q.url.split('?')[0], f = u === '/' ? path.join(D, 'view.html') : u === '/rig.glb' ? path.join(E.WEB, 'rig.glb') : u === '/tex.glb' ? E.MODEL : u.startsWith('/clip/') ? path.join(E.WEB, path.basename(u)) : path.join(E.THREE, u.replace('/three/', ''));
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1', async () => {
  const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await br.newPage(); p.on('console', m => /error/i.test(m.type()) && console.log(m.text())); p.on('pageerror', e => console.log('ERR', e.message)); p.setDefaultTimeout(280000);
  await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.waitForFunction('window.ready'); await p.evaluate(s => { window.SUN = s; }, cam.sun); console.log('objects', await p.evaluate(o => init(o), { W: cam.W, H: cam.H, sun: cam.sun, sky: cam.sky, sunE: cam.sunE })); const [n, miss] = await p.evaluate(c => window.clip(c), clip), st0 = 30 / +(E.OUTFPS || 30); console.log('frames', n, 'missing', miss); { const { frames, ...c0 } = cam; await p.evaluate(c => camera(c), c0); }
  const [a, b, st] = rng.split(':').map(Number);
  const L = []; for (let f = a; f < b && f * st0 <= n - 1; f += st || 1) { const nm = String(f).padStart(4, '0'); if (!fs.existsSync(path.join(out, nm + '.raw')) && !(E.DONE && fs.existsSync(path.join(E.DONE, nm + '.png')))) L.push(f); }
  await p.evaluate(q => { window.FRS = q; }, cam.frames || null);
  for (let i = 0; i < L.length; i += 24) { const k = await p.evaluate(([l, d, u]) => run(l, d, u, window.FRS), [L.slice(i, i + 24), st0, +sub]); console.log('кадры с', L[i], 'всего', k[0], 'за', k[1], 'мс, рисование', k[2].join(' ')); }
  await br.close(); srv.close();
});
