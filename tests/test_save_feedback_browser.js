// Real DOM/save event regression. All network replies are fixtures; no user files are written.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const script=fs.readFileSync(path.join(__dirname,'..','agent-output-optimizer','scripts','.workbench','page-script.js'),'utf8');
const body='<h1>保存状态测试</h1><p>需要保留的正文。</p>';
let shell=fs.readFileSync(path.join(__dirname,'..','agent-output-optimizer','scripts','客户工作页-模板.html'),'utf8')
  .replace(/(<main\b[^>]*>)[\s\S]*?(<\/main>)/,(_,a,b)=>a+body+b)
  .replace(/<script\b[^>]*>\s*\(\(\)=>\{[\s\S]*?<\/script>/,()=>'<script>'+script+'</script>');
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try{
    const page=await browser.newPage();
    await page.clock.install();
    let hash='initial',savedBody=body,saves=0,previewLookups=0;
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',async route=>{
      const url=new URL(route.request().url());
      const headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type,X-Workbench-Session'};
      if(url.pathname==='/view')return route.fulfill({contentType:'text/html',body:shell.replace('</head>','<script>window.__workbenchService="http://127.0.0.1:18790";window.__workbenchPath="D:/save-test.html"</script></head>')});
      if(url.pathname==='/static-html/test.html')return route.fulfill({contentType:'text/html',body:shell});
      if(route.request().method()==='OPTIONS')return route.fulfill({status:204,headers});
      let data={};
      if(url.pathname==='/health')data={service:'ai-talkie-receiver',instanceId:'receiver-v1',ok:true};
      if(url.pathname==='/session'){
        if(route.request().postDataJSON().preview){previewLookups++;data={ok:true,path:'D:\\save-test.html'};}
        else data={ok:true,session:'fixture',hash,body:savedBody,path:'D:\\save-test.html',editable:true};
      }
      if(url.pathname==='/state')data={hash,editable:true};
      if(url.pathname==='/appearance')data={appearance:{version:'fixture',theme:'songshi',opacity:68}};
      if(url.pathname==='/save'){
        saves++;savedBody=route.request().postDataJSON().body;hash='saved-'+saves;
        data={saved:true,hash};
      }
      return route.fulfill({headers,contentType:'application/json',body:JSON.stringify(data)});
    });
    await page.goto('http://127.0.0.1:18159/static-html/test.html');
    const editorLink=page.getByRole('link',{name:'打开可编辑工作页'});
    await editorLink.waitFor();
    await page.clock.runFor(7000);
    assert.equal(new URL(page.url()).port,'18159','A file preview must not navigate itself into an editor');
    assert.equal(await page.locator('main').getAttribute('contenteditable'),'false');
    await editorLink.click();
    await page.waitForURL('http://127.0.0.1:18790/view?*');
    assert.equal(previewLookups,1,'Static preview finds the source without acquiring a writer session');
    await page.waitForFunction(()=>document.getElementById('document').contentEditable==='true');
    for(const width of [390, 920]){
      await page.setViewportSize({width,height:800});
      const layout=await page.evaluate(()=>{
        const button=document.querySelector('#saveBtn').getBoundingClientRect();
        const title=document.querySelector('#saveStatus').getBoundingClientRect();
        const reading=document.querySelector('.tts').getBoundingClientRect();
        return {sameRow:Math.abs(button.top+button.bottom-title.top-title.bottom)<4,
          belowReading:button.top>=reading.bottom,rightGap:innerWidth-button.right,
          aboveContent:document.querySelector('main').getBoundingClientRect().top>=button.bottom};
      });
      assert.ok(layout.sameRow&&layout.belowReading&&layout.rightGap<=14&&layout.aboveContent,JSON.stringify(layout));
    }
    await page.locator('main p').click();
    await page.keyboard.press('End');
    await page.keyboard.insertText('甲');
    await page.clock.runFor(6000);
    await page.keyboard.insertText('乙');
    await page.clock.runFor(6000);
    assert.equal(saves,0,'Active typing must not be interrupted by a periodic save');
    await page.locator('main').dispatchEvent('compositionstart');
    await page.clock.runFor(11000);
    assert.equal(saves,0,'Do not save before the IME commits composition');
    await page.locator('main').dispatchEvent('compositionend');
    await page.clock.runFor(10200);
    await page.waitForFunction(()=>document.getElementById('saveBtn').classList.contains('saved'));
    const savedLabel=await page.locator('#saveBtn').textContent();
    assert.equal(await page.evaluate(()=>document.activeElement.id),'document');
    await page.clock.runFor(12000);
    assert.equal(saves,1,'Idle page must not repeat unchanged automatic saves');
    assert.equal(await page.locator('#saveBtn').textContent(),savedLabel,'Successful save must not reset/flap without a new edit');
    assert.equal(await page.locator('#saveBtn').evaluate(button=>button.classList.contains('saved')),true,'Theme inversion must remain until the document changes');
    await page.keyboard.press('Control+z');
    assert.equal(await page.locator('main p').textContent(),'需要保留的正文。甲','The latest edit must still be undoable');
    await page.keyboard.press('Control+z');
    assert.equal(await page.locator('main p').textContent(),'需要保留的正文。','Native undo must survive a completed automatic save');
    assert.equal(await page.locator('#saveBtn').evaluate(button=>button.classList.contains('saved')),false,'A new edit, not a timer, must reset saved feedback');
    assert.equal(await page.locator('#saveBtn').textContent(),'保存覆盖');
    assert.deepEqual(errors,[]);
    console.log('PASS: idle save status stays inverted; only a real edit resets it; no repeated unchanged saves');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
