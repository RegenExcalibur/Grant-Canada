// SPDX-License-Identifier: Apache-2.0
const {chromium} = require('playwright-core');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

async function run() {
  const root = path.resolve('dist');
  const server = http.createServer((req,res) => {
    const pathname = new URL(req.url, 'http://localhost').pathname;
    const file = path.resolve(root, '.' + (pathname === '/' ? '/index.html' : pathname));
    if (!file.startsWith(root + path.sep)) {res.writeHead(404).end(); return;}
    fs.readFile(file,(error,body)=>{
      if(error) {res.writeHead(404).end();return;}
      res.writeHead(200, {'Content-Type':file.endsWith('.js')?'text/javascript':file.endsWith('.html')?'text/html':'application/octet-stream'});
      res.end(body);
    });
  });
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const url = 'http://127.0.0.1:' + server.address().port;
  let browser;
  try {
    browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium',args:['--no-sandbox']});
    const p = await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});
    const forbidden = [];
    const errors = [];
    p.on('pageerror', err => errors.push(err.message));
    await p.route('**/*', async route => {
      const u = new URL(route.request().url());
      if (u.origin === url) await route.continue();
      else {forbidden.push(u.origin); await route.abort();}
    });
    await p.goto(url);
    await p.getByRole('heading',{name:'Find a starting point for funding'}).waitFor();
    await p.getByText('Sources · 7',{exact:true}).waitFor();
    if(process.env.SCREENSHOT) await p.screenshot({path:process.env.SCREENSHOT});
    assert.equal(await p.locator('html').getAttribute('lang'),'en');
    const checkWidth = async () => assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),true);
    await checkWidth();
    await p.getByRole('button',{name:'Businesses',exact:true}).click();
    await p.getByRole('button',{name:'Municipal',exact:true}).click();
    await p.getByText('Sources · 1',{exact:true}).waitFor();
    await p.getByRole('heading',{name:'Edmonton business funding directory'}).waitFor();
    await p.getByRole('button',{name:'Switch to French'}).click();
    await p.getByRole('heading',{name:'Trouvez par où commencer'}).waitFor();
    assert.equal(await p.locator('html').getAttribute('lang'),'fr');
    await p.getByText('Source liée en anglais',{exact:true}).waitFor();
    await p.getByRole('button',{name:'Effacer les filtres'}).click();
    await p.getByRole('textbox',{name:'Rechercher des sources de financement'}).fill('aide etudes');
    await p.getByRole('button',{name:'Territorial',exact:true}).click();
    await p.getByText('Sources · 1',{exact:true}).waitFor();
    await p.getByRole('heading',{name:'Aide aux études dans les Territoires du Nord-Ouest'}).waitFor();
    await p.getByRole('textbox',{name:'Rechercher des sources de financement'}).fill('not-a-match');
    await p.getByText('Sources · 0',{exact:true}).waitFor();
    await p.getByRole('button',{name:'Effacer les filtres'}).focus();
    await p.keyboard.press('Enter');
    await p.getByText('Sources · 7',{exact:true}).waitFor();
    await p.setViewportSize({width:320,height:800});
    await checkWidth();
    assert.deepEqual(forbidden,[]);
    assert.deepEqual(errors,[]);
    console.log('PASS: English/French render, intersected filters, locale fallback, no-results reset, keyboard activation, no overflow at 320/390 px, no external requests before link activation.');
  } finally {if(browser) await browser.close();await new Promise(r=>server.close(r));}
}
run().catch(err => {console.error(err);process.exitCode=1;});
