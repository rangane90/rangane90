'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const axe = process.env.AXE_SCRIPT || require.resolve('axe-core/axe.min.js');
const root = path.resolve(__dirname, '../../docs');
const routes = ['', 'inventory/', 'inventory/real-data/', 'project-controls/',
  'project-controls/real-data/', 'backlog/', 'backlog/real-data/', 'forecasting/',
  'workforce/', 'workforce/warehouse-case/', 'lean/', 'lean/warehouse-case/'];
const mime = { '.html':'text/html; charset=utf-8', '.css':'text/css', '.js':'text/javascript',
  '.csv':'text/csv', '.png':'image/png', '.svg':'image/svg+xml', '.webp':'image/webp',
  '.woff2':'font/woff2', '.json':'application/json' };

async function run() {
  const server = http.createServer(async (req, res) => {
    try {
      const prefix = '/rangane90/';
      const url = new URL(req.url, 'http://127.0.0.1');
      if (!url.pathname.startsWith(prefix)) throw Error('Unsupported path');
      let file = path.resolve(root, decodeURIComponent(url.pathname.slice(prefix.length)));
      if (file !== root && !file.startsWith(root + path.sep)) throw Error('Unsupported path');
      if ((await fs.stat(file)).isDirectory()) file = path.join(file, 'index.html');
      const body = await fs.readFile(file);
      res.writeHead(200, {'Content-Type':mime[path.extname(file)] || 'application/octet-stream'});
      res.end(body);
    } catch { res.writeHead(404); res.end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}/rangane90/`;
  let browser;
  try {
    browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined});
    const context = await browser.newContext({ reducedMotion:'reduce' });
    const page = await context.newPage();
    const issues = [];
    const targets = new Set();
    function observe(p) {
      p.on('console', m => { if (['error','warning'].includes(m.type())) issues.push(m.text()); });
      p.on('pageerror', e => issues.push(e.message));
      p.on('response', r => { if (r.url().startsWith(base) && r.status() >= 400) issues.push(r.status() + ' ' + r.url()); });
      p.on('requestfailed', r => {
        if (r.failure()?.errorText !== 'net::ERR_ABORTED') issues.push(r.failure()?.errorText + ' ' + r.url());
      });
    }
    observe(page);
    for (const width of [320,390,768,1440]) {
      await page.setViewportSize({width,height:900});
      for (const mode of ['light','dark']) {
        await page.emulateMedia({ colorScheme:mode });
        for (const route of routes) {
          const label = `${width} ${mode} /${route}`;
          assert.equal((await page.goto(base + route)).status(), 200, label);
          assert.equal(await page.locator('h1').count(), 1, label);
          assert.equal(await page.locator('html').getAttribute('data-theme'), mode, label);
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), label + ': overflow');
          assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'),
            'https://rangane90.github.io/rangane90/' + route, label);
          if (width === 320 || width === 1440) {
            await page.addScriptTag({path:axe});
            const errors = await page.evaluate(async () => (await axe.run({
              runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}
            })).violations.map(v => ({rule:v.id, nodes:v.nodes.map(n => n.target)})));
            assert.deepEqual(errors, [], label + ' ' + JSON.stringify(errors));
          }
          if (width === 1440 && mode === 'light') {
            for (const url of await page.locator('a[href], img[src], script[src], link[rel=stylesheet]').evaluateAll(nodes =>
              nodes.map(n => n.href || n.src))) {
              const u = new URL(url, base);
              if (u.href.startsWith(base)) targets.add(u.href);
            }
          }
        }
      }
    }
    for (const url of targets) {
      const requested = new URL(url);
      const response = await context.request.get(requested.href);
      assert(response.ok(), url + ': ' + response.status());
      if (requested.hash && response.headers()['content-type']?.includes('html')) {
        const html = await response.text();
        const fragment = decodeURIComponent(requested.hash.slice(1));
        assert(html.includes('id="' + fragment + '"') || html.includes("id='" + fragment + "'"),
          url + ': missing anchor');
      }
    }
    await page.emulateMedia({colorScheme:'light'});
    await page.goto(base + '#work');
    const cards = page.locator('.card[data-project]:visible');
    assert.equal(await cards.count(), 6);
    await page.getByRole('searchbox').fill('duckdb');
    assert.equal(await cards.count(), 1);
    await page.reload();
    assert.equal(await page.getByRole('searchbox').inputValue(), 'duckdb');
    await page.getByRole('searchbox').fill('no matching test project');
    await page.locator('#clear-filters').click();
    assert.equal(await cards.count(), 6);
    await page.locator('a.card[data-project="inventory"]').focus();
    await page.keyboard.press('Enter');
    await page.getByRole('dialog').waitFor();
    await page.keyboard.press('Escape');
    await page.getByRole('dialog').waitFor({state:'hidden'});
    assert(await page.locator('a.card[data-project="inventory"]').evaluate(n => n === document.activeElement));
    await page.goto(base + '?case=lean#work');
    await page.getByRole('dialog').waitFor();
    await page.locator('#close').click();
    assert(!new URL(page.url()).searchParams.has('case'));
    const other = await context.newPage();
    observe(other);
    await other.goto(base + 'inventory/');
    await other.getByRole('button',{name:'Toggle dark mode'}).click();
    await page.waitForFunction(() => document.documentElement.dataset.theme === 'dark');
    await page.getByRole('button',{name:'Toggle dark mode'}).click();
    await other.waitForFunction(() => document.documentElement.dataset.theme === 'light');
    await other.close();
    await page.goto(base + 'inventory/');
    const initialShort = await page.locator('#short').innerText();
    await page.locator('#site').selectOption({label:'SITE-B'});
    assert.equal(await page.locator('#short').innerText(), '0');
    await page.locator('#reset').click();
    assert.equal(await page.locator('#short').innerText(), initialShort);
    await page.goto(base + 'backlog/');
    await page.getByRole('searchbox').fill('PO–017');
    await page.getByRole('button',{name:'SO-017 / 1'}).click();
    assert.match(await page.locator('#detail').innerText(), /\+14 days/);
    await page.getByRole('searchbox').fill('no matching order');
    await page.getByText('No matching order lines.',{exact:false}).waitFor();
    await page.goto(base + 'workforce/');
    await page.getByLabel('Staffing and workload').selectOption('flex_am');
    assert.equal(await page.locator('#worst').innerText(), '60');
    await page.goto(base + 'lean/');
    const baselineRate = await page.locator('#scenario-rate').innerText();
    await page.getByLabel('Select scenario').selectOption('conservative');
    assert.notEqual(await page.locator('#scenario-rate').innerText(), baselineRate);
    await page.goto(base + 'inventory/real-data/');
    await page.getByLabel('Evaluate',{exact:true}).selectOption({label:'2024-06-29'});
    await page.getByRole('cell',{name:'8,275',exact:true}).waitFor();
    await page.goto(base + 'project-controls/real-data/');
    await page.getByLabel('Reporting month',{exact:true}).selectOption({label:'June 2012'});
    await page.getByRole('heading',{name:'June 2012 · P06'}).waitFor();
    await page.goto(base + 'backlog/real-data/');
    await page.getByLabel('Age threshold for review',{exact:true}).selectOption({label:'90 days or more'});
    await page.getByText('1,930',{exact:true}).first().waitFor();
    await page.goto(base + 'workforce/warehouse-case/?wave=37320');
    await page.getByRole('heading',{name:'Wave 37320'}).waitFor();
    await page.getByRole('link',{name:'Open this wave in the Lean case'}).click();
    await page.getByRole('status').filter({hasText:'37320'}).waitFor();
    await page.goto(base + 'forecasting/');
    const setting = page.getByLabel('Replay scenario');
    await setting.selectOption({label:'Simulated missing observations'});
    assert.match(await page.locator('#scenario-result').innerText(),/Candidate MAE not scored/);
    const plain = await browser.newPage({javaScriptEnabled:false});
    for (const route of routes) {
      assert.equal((await plain.goto(base + route)).status(), 200);
      assert.equal(await plain.getByRole('heading',{level:1}).count(),1);
      assert(await plain.locator('main a[href]').count(), route + ': missing static navigation');
    }
    await plain.close();
    assert.deepEqual(issues, []);
    console.log(`96 view/theme checks; 48 axe scans; ${targets.size} local links/assets; keyboard, filters, cross-tab theme, data explorers, and 12 no-JS routes passed.`);
  } finally { await browser?.close(); server.close(); }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
