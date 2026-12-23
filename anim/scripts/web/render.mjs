// node render.mjs <клип> <камера.json> <папка> <a:b:шаг> <подкадры>   (NODE_PATH с playwright, THREE=папка three, WEB=cache/web, MODEL=glb с текстурами)
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , clip, camf, out, rng, sub = '1'] = process.argv, E = process.env, D = import.meta.dirname; fs.mkdirSync(out, { recursive: true });
const cam = JSON.parse(fs.readFileSync(camf)), mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => {
  if (q.method === 'POST') { const b = []; q.on('data', c => b.push(c)); q.on('end', () => { fs.writeFileSync(path.join(out, path.basename(q.url)), Buffer.concat(b)); r.end(); }); return; }
  const u = q.url.split('?')[0], f = u === '/' ? path.join(D, 'view.html') : u === '/rig.glb' ? path.join(E.WEB, 'rig.glb') : u === '/tex.glb' ? E.MODEL : u.startsWith('/clip/') ? path.join(E.WEB, path.basename(u)) : path.join(E.THREE, u.replace('/three/', ''));
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1', async () => {
  const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await br.newPage(); p.on('console', m => /error/i.test(m.type()) && console.log(m.text())); p.on('pageerror', e => console.log('ERR', e.message)); p.setDefaultTimeout(280000);
  await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.waitForFunction('window.ready'); await p.evaluate(s => { window.SUN = s; }, cam.sun); console.log('objects', await p.evaluate(o => init(o), { W: cam.W, H: cam.H, sun: cam.sun, sky: cam.sky, sunE: cam.sunE })); const [n, miss] = await p.evaluate(c => window.clip(c), clip); console.log('frames', n, 'missing', miss); await p.evaluate(c => camera(c), cam);
  const [a, b, st] = rng.split(':').map(Number);
  for (let f = a; f < Math.min(b, n); f += st || 1) { if (fs.existsSync(path.join(out, String(f).padStart(4, '0') + '.raw'))) continue; const t = Date.now(), k = await p.evaluate(([f, s, u]) => shot(f, s, u), [f, +sub, `/${String(f).padStart(4, '0')}.raw`]); console.log(f, k, Date.now() - t, 'ms'); }
  await br.close(); srv.close();
});
