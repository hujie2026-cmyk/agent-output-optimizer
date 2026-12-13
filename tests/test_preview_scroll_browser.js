// Real DOM regression; mocked loopback replies, no production service or user-file writes.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const source=fs.readFileSync(path.join(__dirname,'..','agent-output-optimizer','scripts','.workbench','page-script.js'),'utf8');
let shell=fs.readFileSync(path.join(__dirname,'..','agent-output-optimizer','scripts','客户工作页-模板.html'),'utf8');
const body='<h1>只读故障与重连回归</h1>'+Array.from({length:90},(_,i)=>`<h2>章节${i}</h2><p>${'正常阅读不能被自动拉回顶部。'.repeat(8)}</p>`).join('');
shell=shell.replace(/(<main\b[^>]*>)[\s\S]*?(<\/main>)/,(_,a,b)=>a+body+b)
 .replace(/<script\b[^>]*>\s*\(\(\)=>\{[\s\S]*?<\/script>/,()=>'<script>'+source+'</script>')
 .replace('</head>','<script>window.__workbenchService="http://127.0.0.1:18790";window.__workbenchPath="D:/test.html"</script></head>');
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try{
    const context=await browser.newContext({viewport:{width:560,height:850}});
    const page=await context.newPage();
    let available=false,sessionCalls=0;
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.context().route('**/*',async route=>{
      const url=new URL(route.request().url());
      if(url.pathname==='/view')return route.fulfill({contentType:'text/html',body:shell});
      let data={};const headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type,X-Workbench-Session'};
      if(route.request().method()==='OPTIONS')return route.fulfill({status:204,headers});
      if(url.port!=='18790'||!available)return route.abort('connectionrefused');
      if(url.pathname==='/health')data={service:'ai-talkie-receiver',instanceId:'receiver-v1',ok:true};
      if(url.pathname==='/session'){sessionCalls++;data={ok:true,session:'test',hash:'new',body,path:'D:\\test.html',editable:true,appearance:null};}
      if(url.pathname==='/state')data={hash:'new',editable:true};
      if(url.pathname==='/appearance')data={appearance:{version:'test',theme:'songshi',opacity:68}};
      return route.fulfill({headers,contentType:'application/json',body:JSON.stringify(data)});
    });
    await page.goto('http://127.0.0.1:18790/view?file=D%3A%2Ftest.html');
    await page.waitForFunction(()=>document.getElementById('saveStatus').textContent.includes('只读'));
    await page.evaluate(()=>window.scrollTo(0,2400));
    const before=await page.evaluate(()=>window.scrollY);
    available=true;
    await page.waitForFunction(()=>document.getElementById('saveStatus').textContent.includes('已连接'),{timeout:8000});
    const after=await page.evaluate(()=>window.scrollY);
    assert.ok(Math.abs(after-before)<20,`Reconnect jumped viewport: ${before} -> ${after}`);
    assert.equal(sessionCalls,1,'No overlapping reconnect sessions');
    assert.equal(await page.locator('#document').getAttribute('contenteditable'),'true');
    assert.deepEqual(errors,[]);
    // A host can recreate the viewer long after the last scroll event, without a browser history entry.
    await page.evaluate(()=>{
      localStorage.setItem('workpage-view-state:d:/test.html',JSON.stringify({x:0,y:3100,outlineTop:350,
        focused:true,caret:0,fromSave:false,ts:Date.now()-180000}));
    });
    const reopened=await page.context().newPage();
    await reopened.goto('http://127.0.0.1:18790/view?file=D%3A%2Ftest.html');
    await reopened.locator('main[contenteditable=true]').waitFor();
    assert.ok(Math.abs(await reopened.evaluate(()=>scrollY)-3100)<20,'Recreated viewer must recover the last reading position even after three minutes');
    assert.notEqual(await reopened.evaluate(()=>document.activeElement.id),'document','Restoring reading position must not grab editor focus');
    console.log('PASS: real preview DOM stays readable and preserves scroll across failed discovery/reconnect');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
