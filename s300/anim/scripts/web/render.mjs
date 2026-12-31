// node render.mjs <клип> <камера.json> <папка> <a:b:шаг> <подкадры>   кадры выхода, OUTFPS 30 или 60   (THREE=папка three, WEB=cache/web, MODEL=glb с текстурами, CHROME=браузер)
// Браузер запускается сам по себе, без Playwright: тот хранит в памяти каждый отправленный кадр. Если браузер упал или встал, он запускается заново с того же места.
import http from 'http'; import fs from 'fs'; import os from 'os'; import path from 'path'; import { spawn } from 'child_process';
const [, , clip, camf, out, rng, sub = '1'] = process.argv, E = process.env, D = import.meta.dirname; fs.mkdirSync(out, { recursive: true });
const cam = JSON.parse(fs.readFileSync(camf)), mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' }, [a, b, st = 1] = rng.split(':').map(Number), st0 = 30 / +(E.OUTFPS || 30), list = [];
for (let f = a; f < b; f += st) { const nm = String(f).padStart(4, '0'); if (!fs.existsSync(path.join(out, nm + '.raw')) && !(E.DONE && fs.existsSync(path.join(E.DONE, nm + '.png')))) list.push(f); }
const got = new Set(), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'view-')), end = c => { over = true; br?.kill('SIGKILL'); setTimeout(() => { fs.rmSync(tmp, { recursive: true, force: true, maxRetries: 5 }); process.exit(c); }, 300); }; let br, last = Date.now(), runs = 0, over = false;
const launch = why => {
  if (over) return; if (why) console.log(why, 'готово', got.size, 'из', list.length); if (runs++ > 6) return end(1); br?.removeAllListeners(); br?.kill('SIGKILL'); last = Date.now(); const prof = path.join(tmp, String(runs));
  br = spawn(E.CHROME || '/opt/pw-browsers/chromium_headless_shell', ['--headless', '--js-flags=--expose-gc', '--disable-component-update', '--disable-background-networking', '--disable-sync', '--disable-default-apps', '--no-sandbox', '--no-first-run', '--disable-extensions', '--mute-audio', '--disable-dev-shm-usage', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=64,64', '--user-data-dir=' + prof, `http://127.0.0.1:${srv.address().port}/`], { stdio: 'ignore' });
  br.on('exit', c => launch('браузер закрылся, код ' + c));
};
// RAWMAX: не больше стольких несобранных кадров на диске, иначе подождать сборщик
const hold = r => { last = Date.now(); if (E.RAWMAX && fs.readdirSync(out).filter(n => n.endsWith('.raw')).length > +E.RAWMAX) setTimeout(hold, 500, r); else r.end(); };
const srv = http.createServer((q, r) => {
  const u = q.url.split('?')[0]; last = Date.now();
  if (q.method === 'POST') { const c = []; q.on('data', x => c.push(x)); q.on('end', () => { const d = Buffer.concat(c); hold(r); if (u === '/log') console.log(d.toString()); else if (u === '/err') { console.log('ERR', d.toString()); end(1); } else if (u === '/done') end(0); else { fs.writeFileSync(path.join(out, path.basename(u)), d); got.add(parseInt(path.basename(u))); } }); return; }
  if (u === '/job.json') { r.writeHead(200, { 'content-type': mime['.json'] }); return r.end(JSON.stringify({ clip, cam, st0, sub: +sub, list: list.filter(f => !got.has(f)) })); }
  const f = u === '/' ? path.join(D, 'view.html') : u === '/rig.glb' ? path.join(E.WEB, 'rig.glb') : u === '/tex.glb' ? E.MODEL : u.startsWith('/clip/') ? path.join(E.WEB, path.basename(u)) : path.join(E.THREE, u.replace('/three/', ''));
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1', () => { if (!list.length) return end(0); launch(); setInterval(() => { if (Date.now() - last > 60000) launch('нет кадров минуту'); }, 3000); });
