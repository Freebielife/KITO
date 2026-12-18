const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{}),headless:true,args:['--no-sandbox']});
 try{
  for(const width of [320,390,800,1280]){
   const page=await browser.newPage({viewport:{width,height:920}});
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));
   await page.route(/^https?:/,route=>route.abort());
   await page.goto(pathToFileURL(path.resolve(process.argv[2]||'index.html')).href,{waitUntil:'load'});
   await page.waitForSelector('#rank');
   const inspect=()=>page.evaluate(()=>({width:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth,lang:document.documentElement.lang,rows:document.querySelectorAll('#rank .row').length,feed:document.querySelectorAll('#feed .row').length,flags:document.querySelectorAll('.brandGlyph').length,flagAnimation:getComputedStyle(document.querySelector('.brandGlyph')).animationName,links:[...document.querySelectorAll('a[href^="#"]')].filter(a=>!document.getElementById(a.hash.slice(1))).map(a=>a.hash),external:[...document.querySelectorAll('script[src],img[src],link[rel="stylesheet"]')].map(el=>el.src||el.href).filter(v=>/^https?:/.test(v))}));
   let before=await inspect();
   assert.equal(before.width,before.scrollWidth,'horizontal overflow');assert.equal(before.links.length,0,'broken anchors');assert.equal(before.external.length,0,'external rendering dependency');assert.ok(before.flags>0,'missing flags');assert.notEqual(before.flagAnimation,'none');assert.ok(before.rows>0,'missing holder rows');assert.ok(before.feed>0,'missing operations');
   assert.equal(await page.locator('.hero .tradeActions a').count(),2);
   const buys=await page.locator('a[href*="TrenchingApp?start=ref_freebie_"]').evaluateAll(els=>els.map(e=>e.href));
   assert.equal(buys.length,2);assert.equal(buys[0],buys[1]);assert.ok(buys[0].endsWith('EQCSLLVQ8qdhEqZUKaiKU7F6sVfnNPmQ4FsCpCo8olo795LP'));
   assert.equal(await page.locator('#links a[href="https://t.me/KitoSoCoolBot"]').count(),1);
   assert.equal(await page.locator('#links a[href*="linktr.ee"] .brandGlyph').count(),0);
   assert.equal(await page.locator('#burned .burnedRow').count(),3);
   assert.equal(await page.locator('#wallets .badgeLegend dt[data-project-badge]').count(),2);
   assert.equal(await page.locator('#wallets .badgeLegend dt[data-project-badge="socool"] img').count(),1);
   await page.locator('#wallets .badgeLegend summary').click();
   const gone=await page.locator('#wallets .badgeLegend').innerText();assert.doesNotMatch(gone,/Author NFT|JVault|NAPIWAS|Joystick|Phoenix|ARNI|VNUK|LUDOMAN/i);
   await page.locator('#wallets .badgeLegend summary').click();
   assert.equal(await page.locator('#pools details[open]').count(),0);
   await page.locator('#pools details summary').first().click();assert.equal(await page.locator('#pools details[open]').count(),1);
   await page.locator('#pools details summary').first().click();
   await page.locator('#en').click();assert.equal((await inspect()).lang,'en');
   if(await page.locator('#holdersMore').isVisible()){await page.locator('#holdersMore').click();assert.equal(await page.locator('#holdersMore').getAttribute('aria-expanded'),'true');await page.locator('#holdersMore').click();}
   await page.locator('#badgeFilterToggle').click();assert.equal(await page.locator('#badgeFilterToggle').getAttribute('aria-expanded'),'true');
   assert.equal(await page.locator('#badgeFilterList input').count(),6);
   await page.locator('#badgeFilterToggle').click();
   await page.locator('#ru').click();assert.equal((await inspect()).lang,'ru');
   const after=await inspect();assert.equal(after.width,after.scrollWidth);assert.deepEqual(errors,[]);
   await page.waitForFunction(()=>!document.getElementById('refreshData').disabled,undefined,{timeout:30000});
   await page.evaluate(()=>window.scrollTo(0,0));
   await page.screenshot({path:path.join(process.env.RUNNER_TEMP||'/tmp',`kito-${width}.png`),fullPage:true});
   console.log(JSON.stringify({viewport:width,...after,errors}));await page.close();
  }
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));
  const full=fs.readFileSync(path.join(path.dirname(path.resolve(process.argv[2]||'index.html')),'data/snapshot.json'),'utf8');
  const expected=JSON.parse(full).trades.rows.length;
  await page.route(/^https?:/,route=>route.request().url().includes('/Freebielife/KITO/main/data/snapshot.json')?route.fulfill({status:200,contentType:'application/json',headers:{'Access-Control-Allow-Origin':'*'},body:full}):route.abort());
  await page.goto(pathToFileURL(path.resolve(process.argv[2]||'index.html')).href,{waitUntil:'load'});
  await page.waitForFunction(n=>snapshot.trades.rows.length===n&&snapshot.tradeHistory.complete===true,expected,{timeout:30000});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390);
  assert.deepEqual(errors,[]);
  console.log('Full archive restored from live snapshot:',expected,'verified trades');
  await page.close();
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1)});
