// Capturas con Edge:  node herramientas/ver.cjs nombre ancho alto carpeta
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright-core');
const http = require('http'), fs = require('fs'), path = require('path');
const [, , n, w, h, sal, ...op] = process.argv, raiz = path.join(__dirname, '../sitio');
const tipos = { html: 'text/html', js: 'text/javascript', css: 'text/css', webp: 'image/webp', svg: 'image/svg+xml', woff2: 'font/woff2' };
const s = http.createServer((q, r) => { const f = path.join(raiz, q.url.split('?')[0] === '/' ? 'index.html' : q.url.split('?')[0]); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': tipos[f.split('.').pop()] || 'text/plain' }); r.end(d || ''); }); });
s.listen(0, async () => {
  const b = await chromium.launch({ channel: 'msedge', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', ...(op.includes('sin3d') ? ['--disable-webgl', '--disable-3d-apis'] : [])] });
  const p = await b.newPage({ viewport: { width: +w, height: +h }, hasTouch: +w < 800, isMobile: +w < 800, reducedMotion: op.includes('quieto') ? 'reduce' : 'no-preference' });
  p.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall/.test(m.text()) && console.log(n, m.type(), m.text().slice(0, 300))); p.on('pageerror', e => console.log(n, 'ERROR', e.message));
  await p.goto(process.env.WEB || `http://127.0.0.1:${s.address().port}/`); await p.waitForTimeout(4500);
  if (!op.includes('sin3d')) await p.waitForSelector('body.listo', { timeout: 15000 }).catch(() => console.log(n, 'nunca quedó listo'));
  const foto = async (k, y) => { await p.evaluate(y => scrollTo({ top: y, behavior: 'instant' }), y); await p.waitForTimeout(1300); await p.screenshot({ path: `${sal}/${n}-${k}.png` }); };
  const t = await p.evaluate(() => Object.fromEntries(['.pista', '.servicios', '.tajo', '.reserva'].map(q => { const e = document.querySelector(q); return [q, [e.getBoundingClientRect().top + scrollY, e.offsetHeight]]; })));
  const H = +h, en = (q, f) => t[q][0] + (t[q][1] - H) * f;
  await foto(0, 0); await foto(1, en('.pista', .4)); await foto(2, en('.pista', .92)); await foto(3, t['.servicios'][0]);
  await foto(4, en('.tajo', .22)); await foto(5, en('.tajo', .62)); await foto(6, en('.tajo', 1)); await foto(7, t['.reserva'][0]);
  console.log(n, 'desborde lateral:', await p.evaluate(() => document.documentElement.scrollWidth - innerWidth));
  if (op.includes('uso')) {
    await p.check('[name=serv][value=afeitado]', { force: true }); await p.check('[name=dia][value="2"]', { force: true }); await p.check('[name=hora][value="15:00"]', { force: true });
    console.log(await p.textContent('#resumen')); await p.evaluate(() => { window.open = u => console.error('ABRE ' + decodeURIComponent(u)); }); await p.click('button[type=submit]');
    await p.click('#t-afeitado', { force: true }); await p.waitForTimeout(400); console.log(await p.textContent('.precio'), await p.textContent('#p-ir'));
    await p.evaluate(() => scrollTo(0, 0));
    await p.waitForFunction(() => scrollY < 2 && getComputedStyle(document.querySelector('.frente')).opacity > .98, null, { timeout: 15000 });
    console.log(n, 'arriba; bajo el botón azul está:', await p.evaluate(() => { const r = document.querySelector('[value=azul]+span').getBoundingClientRect(); return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2).outerHTML; })); await p.click('[value=azul]+span'); console.log(n, 'color:', await p.evaluate(() => document.body.dataset.color)); await p.mouse.move(+w * .8, 200); await p.waitForTimeout(1800); await p.screenshot({ path: `${sal}/${n}-8.png` });
    await foto(9, en('.pista', .92));
  }
  await b.close(); s.close();
});
