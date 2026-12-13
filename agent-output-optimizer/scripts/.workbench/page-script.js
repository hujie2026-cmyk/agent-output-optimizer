(()=>{
  const doc=document.getElementById('document'),outline=document.getElementById('outline'),status=document.getElementById('saveStatus'),saveBtn=document.getElementById('saveBtn');
  if(!doc||doc.dataset.clientReady)return;doc.dataset.clientReady='true';
  const external=window.__workbenchExternal===true;
  const served=Boolean(window.__workbenchService&&window.__workbenchPath);
  document.getElementById('saveHint')?.remove();
  const topbar=document.querySelector('.topbar');
  const saveRow=document.querySelector('.workpage-save-row')||document.createElement('div');
  if(!saveRow.isConnected){
    const brand=document.querySelector('.side>.brand');
    saveRow.className='workpage-save-row';
    const oldDock=saveBtn.closest('.dock');
    saveRow.append(saveBtn);
    if(oldDock&&!oldDock.children.length)oldDock.remove();
    brand?.remove();
    topbar.append(saveRow);
  }
  saveRow.querySelector('.workpage-title')?.remove();
  saveRow.insertBefore(status,saveBtn);
  const editorLink=document.createElement('a');
  editorLink.className='workpage-editor-link';editorLink.textContent='打开可编辑工作页';editorLink.hidden=true;
  saveRow.insertBefore(editorLink,saveBtn);
  const readStatus=document.createElement('span');readStatus.id='readStatus';readStatus.className='tts-hint';readStatus.setAttribute('aria-live','polite');
  document.querySelector('.tts').append(readStatus);
  const shellStyle=document.createElement('style');shellStyle.textContent='#readStatus:empty{display:none}.workbench-btn{border:1px solid var(--line);border-radius:9px;padding:7px 12px;background:rgba(var(--panel-rgb),.95);color:var(--accent-deep);font:600 13px "Microsoft YaHei";cursor:pointer}.workbench-btn:disabled{opacity:.6}.tts{flex-wrap:wrap;max-width:100%}.side{top:calc(var(--toolbar-height,70px) + 8px)}';document.head.append(shellStyle);
  shellStyle.textContent+=`
  /* Independently scroll the outline; keep its header and the document stationary. */
  .side{align-self:start;display:flex;flex-direction:column;min-height:0;box-sizing:border-box;max-height:calc(100vh - var(--toolbar-height,70px) - 24px);max-height:calc(100dvh - var(--toolbar-height,70px) - 24px);overflow:hidden}
  .word-stats-summary{flex:0 0 auto;margin-top:8px;padding:6px 8px;border-radius:8px;background:rgba(127,127,127,.09);border:1px solid var(--line);font-size:12px;color:var(--muted);display:flex;justify-content:space-between;align-items:center}
  .word-stats-summary strong{color:var(--accent-deep);font-weight:800;font-variant-numeric:tabular-nums}
  .side>.outline a{display:flex;justify-content:space-between;align-items:baseline;gap:6px}
  .outline-title{flex:1 1 auto;min-width:0;word-break:break-word}
  .outline-count{flex:0 0 auto;font-size:11px;font-weight:700;color:var(--accent-deep);background:rgba(127,127,127,.10);border-radius:999px;padding:1px 6px;white-space:nowrap;font-variant-numeric:tabular-nums}
  .b1-copy-panel{flex:0 0 auto;margin-top:10px;padding-bottom:10px;border-bottom:1px solid var(--line);display:grid;gap:5px}
  .b1-copy-panel[hidden]{display:none!important}
  .b1-copy-head{display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:800;color:var(--accent-deep)}
  .b1-copy-reset{border:0;background:transparent;color:var(--muted);font-size:11px;cursor:pointer;padding:0;text-decoration:underline}
  .b1-copy-btn{display:flex;justify-content:space-between;align-items:center;gap:6px;width:100%;border:1px solid var(--line);border-radius:8px;padding:6px 8px;background:rgba(var(--panel-rgb),.92);color:var(--ink);font:600 12px "Microsoft YaHei";cursor:pointer;text-align:left;transition:all .15s}
  .b1-copy-btn:hover{border-color:var(--accent);color:var(--accent-deep)}
  .b1-copy-btn.copied{border-color:#2e7d6b;background:rgba(46,125,107,.10);color:#1c5346}
  .b1-copy-btn small{font-size:10.5px;color:var(--muted);font-weight:500;white-space:nowrap}
  .b1-copy-btn.copied small{color:#1c5346;font-weight:700}
  .b1-copy-note{font-size:10.5px;line-height:1.4;color:var(--muted)}
  .b1-block{margin:10px 0}
  .b1-block[data-copy-role="excerpt"]{background:rgba(58,170,216,.08);border-left:4px solid #3AAAD8;border-radius:0 9px 9px 0;padding:10px 14px}
  .b1-block[data-copy-role="alt-long-titles"],.b1-block[data-copy-role="alt-short-titles"],.b1-block[data-copy-role="short-title"],.b1-block[data-copy-role="short-body"],.b1-block[data-copy-role="short-body-and-tags"],.b1-block[data-copy-role="tags"]{background:rgba(127,127,127,.07);border:1px dashed var(--line);border-radius:10px;padding:10px 14px}
  .b1-block[data-copy-role="short-body"] p,.b1-block[data-copy-role="short-body-and-tags"] p{margin:1.8em 0}
  .inline-copy-btn{display:inline-flex;gap:4px;margin-left:8px;vertical-align:middle;user-select:none}
  .inline-copy-btn button{border:1px solid var(--line);border-radius:6px;padding:1px 7px;background:rgba(var(--panel-rgb),.95);color:var(--accent-deep);font:600 11px/1.5 "Microsoft YaHei";cursor:pointer}
  .inline-copy-btn button:hover{border-color:var(--accent);background:var(--accent);color:#fff}
  .inline-copy-btn button.copied{border-color:#2e7d6b;background:#2e7d6b;color:#fff}
  .side>.outline{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden;overscroll-behavior-y:contain;scrollbar-gutter:stable;scrollbar-width:thin;scrollbar-color:var(--accent) transparent;grid-auto-rows:max-content;align-content:start}
  .side>.outline::-webkit-scrollbar{width:7px}
  .side>.outline::-webkit-scrollbar-thumb{background:var(--accent);border-radius:8px}
  .side>.outline::-webkit-scrollbar-track{background:rgba(127,127,127,.08);border-radius:8px}
  .topbar{display:flex;flex-direction:column;flex-wrap:nowrap;gap:5px;padding:5px 12px 7px;align-items:stretch;background:rgba(var(--panel-rgb),.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
  .topbar>.tcontrols{order:1;display:flex;flex-wrap:nowrap;gap:7px;align-items:center;width:100%}
  .topbar>.tts{order:2;margin:0;gap:6px;width:100%;max-width:100%;padding:5px 7px;align-items:center;flex-wrap:nowrap}
  .topbar>.workpage-save-row{order:3;display:flex;align-items:center;gap:8px;min-width:0}
  .workpage-save-row>.status{order:0;min-width:0;max-width:min(52vw,32rem);font-size:11px;padding:2px 7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .workpage-editor-link{font-size:12px;font-weight:700;color:var(--accent-deep);white-space:nowrap}
  .opac,.ctrl{padding:5px 9px;box-shadow:0 2px 8px rgba(0,0,0,.10);gap:6px}.ctrl select{max-width:150px}.opac input{width:80px}
  .shortcut-note{margin-left:2px;font-size:11px;color:var(--muted);line-height:1.3;white-space:nowrap}
  #windowKeyHint{font-size:11px;line-height:1.5;color:var(--accent-deep);white-space:nowrap;margin-left:auto}
  .tts select{max-width:95px;padding:5px}.tts button{padding:6px 10px;white-space:nowrap}
  #saveBtn{flex:0 0 auto;margin-left:auto;padding:5px 10px;border:2px solid var(--accent);border-radius:8px;background:var(--accent);color:#fff;font:700 12px "Microsoft YaHei";white-space:nowrap;cursor:pointer}
  #saveBtn:disabled{opacity:.55;cursor:not-allowed}
  #saveBtn.saved{background:#fff;color:var(--accent)}
  #saveBtn.error{background:#a85249;border-color:#a85249}
  #readStatus{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);padding:0;border:0;margin:0}
  #readStatus[data-warning="true"],#readStatus[data-loading="true"]{width:max-content;height:auto;max-width:min(360px,calc(100vw - 32px));box-sizing:border-box;overflow:visible;clip-path:none;padding:8px 12px;border:1px solid var(--accent);margin-top:5px;top:100%;left:7px;right:auto;background:rgba(var(--panel-rgb),.98);color:var(--accent-deep);font-size:13px;font-weight:400;line-height:1.55;text-align:left;white-space:pre-line;letter-spacing:normal;text-shadow:none;z-index:8}
  @media(max-width:600px){.topbar{padding:4px 8px 6px}.opac input{width:48px}.opac,.ctrl{padding:4px 7px;gap:4px}.ctrl select{max-width:105px}.tts select{max-width:73px;padding:4px 3px;font-size:12px}.tts button{padding:6px 7px;font-size:13px}.shortcut-note,#windowKeyHint{font-size:10px}.topbar>.tts{gap:4px;padding:4px}}
  `;
  const windowKeyHint=document.createElement('span');windowKeyHint.id='windowKeyHint';
  windowKeyHint.textContent=external?'Alt+W / Esc 退回侧栏':'Alt+W 独立窗口编辑 / 退回侧栏';
  const readButton=document.getElementById('speakBtn'),readKeyHint=document.createElement('span');readKeyHint.className='shortcut-note';readKeyHint.textContent='Alt+Q 朗读 / 暂停 / 继续';
  document.getElementById('stopSpeakBtn')?.remove();
  readButton.insertAdjacentElement('afterend',readKeyHint);
  document.querySelector('.tts').append(windowKeyHint);
  new MutationObserver(()=>{readStatus.dataset.warning=String(/不可用|失败|未找到|无法确认|被占用/.test(readStatus.textContent));readStatus.dataset.loading=String(/正在|准备中|即将/.test(readStatus.textContent));readButton.setAttribute('aria-busy',readStatus.dataset.loading);if(readStatus.textContent)readButton.title=readStatus.textContent;}).observe(readStatus,{childList:true,characterData:true,subtree:true});
  new ResizeObserver(()=>document.documentElement.style.setProperty('--toolbar-height',topbar.offsetHeight+'px')).observe(topbar);
  let clientId='';try{clientId=sessionStorage.getItem('workbench-client')||crypto.randomUUID();sessionStorage.setItem('workbench-client',clientId);}catch(e){clientId=String(Date.now())+'-'+Math.random();}
  let appearanceId='';try{appearanceId=localStorage.getItem('workbench-appearance-client')||crypto.randomUUID();localStorage.setItem('workbench-appearance-client',appearanceId);}catch(e){appearanceId=clientId;}
  // A shared preview origin/sessionStorage is not a unique live page.
  if(!window.__workbenchViewId)try{window.__workbenchViewId=crypto.randomUUID();}catch(e){window.__workbenchViewId=String(Date.now())+'-'+Math.random();}
  const bg=document.querySelector('.bg'),themePick=document.getElementById('themePick'),opac=document.getElementById('opac'),file=document.getElementById('customImg');
  document.querySelector('.tcontrols').prepend(themePick.closest('.ctrl'));
  const documentId=doc.dataset.workbenchId,AUTO_SAVE_MS=10000;
  let draftKey='';
  const TKEY='ai-talkie-receiver-theme',OKEY='ai-talkie-receiver-opacity';
  const GUOFENG=['qinglv','qifeng','caihui','dancai','jinbi','jinlan','caimo','heli','fencai','yulan','xiangyun','xuejing','huaniao'];
  let service='',session='',expected=doc.dataset.bodyHash,dirty=false,busy=false,connected=false,revision=0,autoTimer=0,customBg='',composing=false;
  let editable=false,conflict=false,handoffBusy=false,saveFlight=null,pollBusy=false,latestRemote=null,externalIsOpen=external,closing=false,handoffDraft=false;
  let appearanceVersion='',appearanceDirty=false,appearanceFlight=null,appearanceSupported=null,appearanceRetryAt=0;
  status.setAttribute('aria-live','polite');
  function saveState(text,error=false){status.textContent=connected?'停笔后自动保存'+(text?' · '+text:''):(text||'正在连接…');status.title=status.textContent;status.dataset.error=error?'true':'false';status.style.color=error?'#b3261e':'';}
  function rememberDraft(){if(draftKey)try{localStorage.setItem(draftKey,JSON.stringify({expected,body:cleanBody()}));}catch(e){}}
  function editMode(allowed){editable=!!allowed&&!conflict;const value=String(editable);if(doc.contentEditable!==value)doc.contentEditable=value;saveBtn.disabled=!editable||busy;}
  function replaceDocumentBody(body){
    if(body===doc.innerHTML||body===cleanBody())return;
    const x=window.scrollX,y=window.scrollY;
    doc.innerHTML=body;
    // Reconnection/synchronisation is not a navigation command.
    window.scrollTo({left:x,top:y,behavior:'instant'});
  }
  const resolveBtn=document.createElement('button');resolveBtn.type='button';resolveBtn.className='workbench-btn';resolveBtn.textContent='核对原文件';resolveBtn.hidden=true;topbar.append(resolveBtn);
  resolveBtn.addEventListener('click',()=>{if(!latestRemote)return;if(confirm('原文件已变化。当前未保存草稿已保留在本机。是否加载原文件的最新内容进行核对？')){rememberDraft();doc.innerHTML=latestRemote.body;expected=latestRemote.hash;doc.dataset.bodyHash=expected;dirty=false;conflict=false;latestRemote=null;resolveBtn.hidden=true;revision++;stopSpeak();model=null;buildOutline();enhanceB1Workpage();saveState('已加载最新原文件');pollState();}});

  function currentFilePath(){
    const absolute=value=>typeof value==='string'&&/^(?:[A-Za-z]:[\\/]|\\\\[^\\]+\\[^\\]+(?:\\|$))/.test(value)&&!/[\r\n\0]/.test(value);
    if(absolute(window.__workbenchPath))return window.__workbenchPath;
    // An HTTP preview route is not a disk path. Resolve its registered body instead.
    if(location.protocol!=='file:')return '';
    try{
      let value=decodeURIComponent(location.pathname);
      if(location.hostname)value='\\\\'+location.hostname+value.replace(/\//g,'\\');
      else{if(/^\/[A-Za-z]:\//.test(value))value=value.slice(1);value=value.replace(/\//g,'\\');}
      return absolute(value)?value:'';
    }catch(error){return '';}
  }
  const viewKey='workpage-view-state:'+String(window.__workbenchPath||currentFilePath()||location.pathname||document.title||documentId).toLowerCase();
  const initialView=loadViewState();
  let viewRestoring=Boolean(initialView),lastViewState='';
  function saveViewState(){
    if(viewRestoring)return;
    const raw=JSON.stringify({x:window.scrollX,y:window.scrollY,outlineTop:outline.scrollTop});
    if(raw===lastViewState)return;
    lastViewState=raw;
    try{sessionStorage.setItem(viewKey,raw);}catch(e){}
    try{localStorage.setItem(viewKey,raw);}catch(e){}
  }
  function loadViewState(){
    let raw='';
    try{raw=sessionStorage.getItem(viewKey)||'';}catch(e){}
    if(!raw){try{raw=localStorage.getItem(viewKey)||'';}catch(e){}}
    if(!raw)return null;
    try{
      const st=JSON.parse(raw);
      return st&&Number.isFinite(st.y)&&st.y>=0?st:null;
    }catch(e){return null;}
  }
  function restoreViewState(){
    if(!viewRestoring)return;
    window.scrollTo({left:initialView.x||0,top:initialView.y,behavior:'instant'});
    if(Number.isFinite(initialView.outlineTop))outline.scrollTop=initialView.outlineTop;
    if(Math.abs(window.scrollY-initialView.y)<2||document.readyState==='complete')viewRestoring=false;
  }
  // In-page links take priority over a saved position.
  if(location.hash)viewRestoring=false;
  if(viewRestoring&&'scrollRestoration'in history){try{history.scrollRestoration='manual';}catch(e){}}
  window.addEventListener('scroll',saveViewState,{passive:true});
  outline.addEventListener('scroll',saveViewState,{passive:true});
  for(const event of ['wheel','pointerdown','keydown','touchstart']){
    window.addEventListener(event,()=>{viewRestoring=false;},{once:true,passive:true});
  }
  const sideEl=document.querySelector('.side');
  const wordStatsSummary=document.createElement('div');
  wordStatsSummary.id='wordStatsSummary';wordStatsSummary.className='word-stats-summary';
  wordStatsSummary.innerHTML='<span>正文实时字数</span><strong>0 字</strong>';
  sideEl.insertBefore(wordStatsSummary,outline);
  function cleanHeadingLabel(raw){
    return String(raw||'').trim().replace(/[（(]\s*(?:约\s*)?\d+\s*字\s*[）)]\s*$/,'').trim()||'未命名小节';
  }
  function countDocWords(headings){
    const headingIdx=new Map();
    headings.forEach((h,i)=>headingIdx.set(h,i));
    const counts=new Array(headings.length).fill(0);
    let totalBody=0,activeH2=-1,activeH3=-1;
    const walker=document.createTreeWalker(doc,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT,{
      acceptNode(n){
        if(n.nodeType===1){
          const tag=n.tagName;
          if(tag==='SCRIPT'||tag==='STYLE'||(n.classList&&n.classList.contains('inline-copy-btn')))return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
        if(!n.nodeValue||!/\S/.test(n.nodeValue))return NodeFilter.FILTER_SKIP;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    while(walker.nextNode()){
      const n=walker.currentNode;
      if(n.nodeType===1){
        const idx=headingIdx.get(n);
        if(idx!==undefined){
          if(n.tagName==='H2'){activeH2=idx;activeH3=-1;}
          else if(n.tagName==='H3'){activeH3=idx;}
        }
        continue;
      }
      let p=n.parentElement,inHeading=false;
      while(p&&p!==doc){
        if(/^H[1-6]$/.test(p.tagName)){inHeading=true;break;}
        p=p.parentElement;
      }
      if(inHeading)continue;
      const len=n.nodeValue.replace(/\s+/g,'').length;
      if(!len)continue;
      totalBody+=len;
      if(activeH2>=0)counts[activeH2]+=len;
      if(activeH3>=0&&activeH3!==activeH2)counts[activeH3]+=len;
    }
    return {totalBody,counts};
  }
  function buildOutline(){
    const outlineTop=outline.scrollTop;
    outline.replaceChildren();
    const headings=[...doc.querySelectorAll('h2,h3')];
    const {totalBody,counts}=countDocWords(headings);
    wordStatsSummary.innerHTML='<span>正文实时字数</span><strong>'+totalBody+' 字</strong>';
    let n=0;
    headings.forEach((h,idx)=>{
      if(!h.id)h.id='section-'+(++n);else n++;
      const a=document.createElement('a');a.href='#'+h.id;
      if(h.tagName==='H3')a.classList.add('sub');
      const titleSpan=document.createElement('span');titleSpan.className='outline-title';
      titleSpan.textContent=cleanHeadingLabel(h.textContent);
      const countSpan=document.createElement('span');countSpan.className='outline-count';
      countSpan.textContent=counts[idx]+'字';
      a.append(titleSpan,countSpan);
      outline.append(a);
    });
    outline.scrollTop=outlineTop;
  }

  // ===== B1 长文 6 步一键复制面板 + 备选标题快捷操作 =====
  const b1CopyPanel=document.createElement('div');
  b1CopyPanel.id='b1CopyPanel';b1CopyPanel.className='b1-copy-panel';b1CopyPanel.hidden=true;
  const B1_COPY_STEPS=[
    {role:'long-title',label:'1. 长文标题',rich:false},
    {role:'long-body',label:'2. 长文正文',rich:true},
    {role:'excerpt',label:'3. 封面引文',rich:false},
    {role:'short-title',label:'4. 短文标题',rich:false},
    {role:'short-body-and-tags',label:'5. 正文＋标签',rich:false,blankHtml:true},
    {role:'short-body',label:'5. 短文正文',rich:false,blankHtml:true},
    {role:'tags',label:'6. 标签词',rich:false}
  ];
  const b1PanelHead=document.createElement('div');b1PanelHead.className='b1-copy-head';
  b1PanelHead.innerHTML='<span>📋 发布一键复制</span>';
  const b1ResetBtn=document.createElement('button');b1ResetBtn.type='button';b1ResetBtn.className='b1-copy-reset';b1ResetBtn.textContent='重置勾选';
  b1PanelHead.append(b1ResetBtn);
  b1CopyPanel.append(b1PanelHead);
  const b1BtnMap=new Map();
  B1_COPY_STEPS.forEach(step=>{
    const btn=document.createElement('button');btn.type='button';btn.className='b1-copy-btn';btn.dataset.role=step.role;
    const lbl=document.createElement('span');lbl.textContent=step.label;
    const tag=document.createElement('small');tag.textContent='复制';
    btn.append(lbl,tag);
    btn.addEventListener('click',()=>copyB1Role(step,btn,tag));
    b1CopyPanel.append(btn);
    b1BtnMap.set(step.role,{btn,tag});
  });
  const b1CopyNote=document.createElement('div');b1CopyNote.className='b1-copy-note';
  b1CopyNote.textContent='朗读仅读长文主体（已跳过引文/备选/短文/标签）';
  b1CopyPanel.append(b1CopyNote);
  b1ResetBtn.addEventListener('click',()=>{b1BtnMap.forEach(({btn,tag})=>{btn.classList.remove('copied');tag.textContent='复制';});});
  sideEl.insertBefore(b1CopyPanel,outline);

  function cloneCleanBlock(el,stripHeading){
    const c=el.cloneNode(true);
    c.querySelectorAll('.inline-copy-btn,msreadoutspan,[class*="msreadout"],.tts-hl').forEach(n=>{
      if(n.classList&&(n.classList.contains('inline-copy-btn')))n.remove();else unwrap(n);
    });
    if(stripHeading)c.querySelectorAll('h1,h2,h3,h4,.kicker').forEach(n=>n.remove());
    return c;
  }
  function extractBlocksPlain(root){
    const parts=[];
    const kids=[...root.children];
    if(!kids.length)return root.textContent.trim();
    kids.forEach(el=>{
      if(el.tagName==='HR')return;
      if(el.tagName==='UL'||el.tagName==='OL'){
        [...el.querySelectorAll('li')].forEach(li=>{const t=li.textContent.trim();if(t)parts.push(t);});
      }else{
        const t=el.innerText!==undefined?el.innerText:el.textContent;
        const clean=(t||'').replace(/\r\n/g,'\n').trim();
        if(clean)parts.push(clean);
      }
    });
    return parts.join('\n\n').trim();
  }
  function escapeHtmlText(s){
    return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }
  function getB1Payload(role,blankHtml){
    if(role==='long-title'){
      const box=doc.querySelector('[data-copy-role="long-title"]');
      const h1=box?(box.querySelector('h1,p')||box):doc.querySelector('h1');
      if(!h1)return null;
      const t=cloneCleanBlock(h1,false).textContent.trim();
      return t?{plain:t,html:''}:null;
    }
    const box=doc.querySelector('[data-copy-role="'+role+'"]');
    if(!box)return null;
    if(role==='long-body'){
      const c=cloneCleanBlock(box,false);
      c.querySelectorAll('hr').forEach(n=>n.remove());
      const plain=extractBlocksPlain(c);
      return plain?{plain,html:c.innerHTML.trim()}:null;
    }
    const c=cloneCleanBlock(box,true);
    const plain=extractBlocksPlain(c);
    if(!plain)return null;
    if(blankHtml){
      const paras=plain.split('\n\n').filter(Boolean);
      const html=paras.map(p=>'<p>'+escapeHtmlText(p).replace(/\n/g,'<br>')+'</p>').join('<p><br></p>');
      return {plain,html};
    }
    return {plain,html:''};
  }
  async function writeClipboard(plain,richHtml){
    if(richHtml&&navigator.clipboard&&window.ClipboardItem){
      try{
        await navigator.clipboard.write([new ClipboardItem({
          'text/html':new Blob([richHtml],{type:'text/html'}),
          'text/plain':new Blob([plain],{type:'text/plain'})
        })]);
        return true;
      }catch(e){}
    }
    if(navigator.clipboard&&navigator.clipboard.writeText){
      try{await navigator.clipboard.writeText(plain);return true;}catch(e){}
    }
    const ta=document.createElement('textarea');ta.value=plain;ta.style.position='fixed';ta.style.opacity='0';
    document.body.append(ta);ta.select();
    let ok=false;try{ok=document.execCommand('copy');}catch(e){}
    ta.remove();return ok;
  }
  async function copyB1Role(step,btn,tag){
    const payload=getB1Payload(step.role,Boolean(step.blankHtml));
    if(!payload){tag.textContent='无内容';return;}
    const ok=await writeClipboard(payload.plain,(step.rich||step.blankHtml)?payload.html:'');
    if(ok){
      btn.classList.add('copied');
      const len=payload.plain.replace(/\s+/g,'').length;
      tag.textContent='✓ '+len+'字';
    }else{
      tag.textContent='失败';
    }
  }
  function attachAltTitleButtons(role,targetSelector){
    const box=doc.querySelector('[data-copy-role="'+role+'"]');
    if(!box)return;
    box.querySelectorAll('.inline-copy-btn').forEach(n=>n.remove());
    const items=[...box.querySelectorAll('li,p')];
    items.forEach(item=>{
      const rawText=item.textContent.trim();
      if(!rawText)return;
      const wrap=document.createElement('span');wrap.className='inline-copy-btn';wrap.setAttribute('contenteditable','false');
      const copyBtn=document.createElement('button');copyBtn.type='button';copyBtn.textContent='复制';
      const cleanTitle=()=>cloneCleanBlock(item,false).textContent.replace(/^\d+[.、]\s*/,'').trim();
      copyBtn.addEventListener('click',async e=>{
        e.preventDefault();e.stopPropagation();
        const t=cleanTitle();
        if(await writeClipboard(t,'')){copyBtn.classList.add('copied');copyBtn.textContent='✓';setTimeout(()=>{copyBtn.classList.remove('copied');copyBtn.textContent='复制';},1500);}
      });
      wrap.append(copyBtn);
      item.append(wrap);
    });
  }
  function enhanceB1Workpage(){
    const hasLong=Boolean(doc.querySelector('[data-copy-role="long-body"]')||doc.querySelector('[data-copy-role="excerpt"]'));
    const hasShortUnified=Boolean(doc.querySelector('[data-copy-role="short-body-and-tags"]'));
    const hasShort=hasShortUnified||Boolean(doc.querySelector('[data-copy-role="short-body"]'));
    const hasB1=hasLong||hasShort;
    b1CopyPanel.hidden=!hasB1;
    if(!hasB1)return;
    b1CopyNote.textContent=hasLong?'朗读仅读长文主体（已跳过引文/备选/短文/标签）':'标题与「正文＋标签」分两步一键复制，段间已含真实空行';
    B1_COPY_STEPS.forEach(step=>{
      const ref=b1BtnMap.get(step.role);if(!ref)return;
      const p=getB1Payload(step.role,Boolean(step.blankHtml));
      ref.btn.disabled=!p;
      const hideSeparate=hasShortUnified&&(step.role==='short-body'||step.role==='tags');
      const hideMissingUnified=!hasShortUnified&&(step.role==='short-body-and-tags');
      ref.btn.hidden=Boolean(hideSeparate||hideMissingUnified||(!hasLong&&!p));
      if(!ref.btn.classList.contains('copied'))ref.tag.textContent=p?'复制':'空';
    });
    attachAltTitleButtons('alt-long-titles','h1');
    attachAltTitleButtons('alt-short-titles','[data-copy-role="short-title"] p');
  }

  function paintBg(name){
    const generation=(paintBg.generation||0)+1;paintBg.generation=generation;
    if(paintBg.objectUrl){URL.revokeObjectURL(paintBg.objectUrl);paintBg.objectUrl='';}
    if(name==='custom'){ bg.style.backgroundImage=customBg?('url("'+customBg+'")'):''; return; }
    // Served pages can paint the selected image before the editing session connects.
    const themeService=service||(window.__workbenchPath&&location.protocol==='http:'?location.origin:'');
    bg.style.backgroundImage='';
    if(!GUOFENG.includes(name)||!themeService)return;
    const imageUrl=themeService+'/theme/'+name+'.jpg';
    if(themeService===location.origin){bg.style.backgroundImage='url("'+imageUrl+'")';return;}
    // Some host previews permit loopback fetch but block cross-port image sources.
    // Read the same local asset as a Blob; do not weaken the host's CSP.
    return fetch(imageUrl,{cache:'force-cache',signal:AbortSignal.timeout(5000)})
      .then(response=>{if(!response.ok)throw new Error('背景图读取失败');return response.blob();})
      .then(blob=>{
        if(generation!==paintBg.generation)return;
        paintBg.objectUrl=URL.createObjectURL(blob);
        bg.style.backgroundImage='url("'+paintBg.objectUrl+'")';bg.title='';
      }).catch(()=>{if(generation===paintBg.generation)bg.title='背景图暂不可用，保留当前配色；连接恢复后重新选此风格即可';});
  }
  function applyTheme(name){
    if(![...themePick.options].some(o=>o.value===name)) name='nuan';
    current=name;document.documentElement.setAttribute('data-theme',name);themePick.value=name;
    try{localStorage.setItem(TKEY,name)}catch(e){}
    paintBg(name);
  }
  function appearanceSnapshot(){return {theme:themePick.value,opacity:Number(opac.value),customBg};}
  function applyRemoteAppearance(value){
    if(!value||appearanceDirty||appearanceFlight||value.version===appearanceVersion)return;
    appearanceVersion=value.version;customBg=value.customBg||'';
    opac.value=value.opacity;document.documentElement.style.setProperty('--pa',(value.opacity/100).toFixed(2));
    try{localStorage.setItem(OKEY,String(value.opacity));}catch(e){}
    applyTheme(value.theme);
  }
  function publishAppearance(){
    appearanceDirty=true;
    if(!connected||appearanceFlight)return appearanceFlight||Promise.resolve(false);
    if(appearanceSupported===false){saveState('风格同步需重启本地服务后生效',true);return Promise.resolve(false);}
    appearanceFlight=(async()=>{
      try{
        while(appearanceDirty){
          appearanceDirty=false;
          const response=await fetch(service+'/appearance',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:JSON.stringify(appearanceSnapshot()),signal:AbortSignal.timeout(5000)});
          const result=await response.json();
          if(!response.ok)throw new Error(response.status===404?'样式同步需重启本地服务后生效':result.error||'样式同步失败');
          appearanceVersion=result.appearance.version;appearanceRetryAt=0;
        }
        return true;
      }catch(error){appearanceDirty=true;appearanceRetryAt=Date.now()+3000;saveState('风格尚未同步，正在重试：'+error.message,true);return false;}
      finally{appearanceFlight=null;}
    })();return appearanceFlight;
  }
  [...themePick.options].filter(o=>o.value==='__upload').forEach(o=>o.remove());
  let uploadOption=[...themePick.options].find(o=>o.value==='custom');
  if(!uploadOption){uploadOption=document.createElement('option');uploadOption.value='custom';themePick.append(uploadOption);}
  uploadOption.textContent='上传自己的风格背景图';
  const uploadWrap=file.closest('.up-wrap');themePick.parentElement.append(file);if(uploadWrap)uploadWrap.remove();
  themePick.addEventListener('change',()=>{if(themePick.value==='custom'){themePick.value=document.documentElement.getAttribute('data-theme')||'songshi';file.click();}else{applyTheme(themePick.value);publishAppearance();}});
  opac.addEventListener('input',()=>{document.documentElement.style.setProperty('--pa',(opac.value/100).toFixed(2));try{localStorage.setItem(OKEY,opac.value)}catch(e){}});
  opac.addEventListener('change',publishAppearance);
  file.addEventListener('change',()=>{const f=file.files&&file.files[0];if(!f)return;const r=new FileReader();r.onload=()=>{customBg=r.result;applyTheme('custom');publishAppearance();};r.readAsDataURL(f);});

  function queueAutoSave(){
    clearTimeout(autoTimer);
    if(dirty&&!composing)autoTimer=setTimeout(()=>{if(!composing&&connected&&editable&&!busy)saveHtml(true);},external?1200:AUTO_SAVE_MS);
  }

  // 关键：清理临时朗读元素必须先原位展开子节点再移除包装，绝不能连同文字一起删
  function unwrap(node){
    const p=node.parentNode;
    if(!p)return;
    while(node.firstChild)p.insertBefore(node.firstChild,node);
    p.removeChild(node);
  }
  function cleanBody(){
    const c=doc.cloneNode(true);
    c.querySelectorAll('.inline-copy-btn').forEach(el=>el.remove());
    c.querySelectorAll('msreadoutspan,[class*="msreadout"],.tts-hl').forEach(unwrap);
    if(c.normalize)c.normalize();
    return c.innerHTML;
  }

  async function saveHtml(automatic=false){
    if(!connected||!editable||conflict||composing)return false;
    if(busy){const ok=await saveFlight;return ok&&dirty?saveHtml(automatic):ok;}
    busy=true;saveBtn.disabled=true;saveBtn.classList.remove('saved','error');saveBtn.textContent='保存中…';
    saveViewState();
    saveState(automatic?'自动保存中…':'正在保存…');const atStart=revision;
    saveFlight=(async()=>{
      try{
        const response=await fetch(service+'/save',{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:JSON.stringify({expected,body:cleanBody()}),signal:AbortSignal.timeout(12000)});
        const result=await response.json();
        // 无论是侧栏还是外置，只要保存成功一律更新本地状态
        // if(!external&&(handoffBusy||externalIsOpen)){return response.ok&&!!result.saved;}
        if(!response.ok||!result.saved){
          if(response.status===409){/* 不锁死可编辑状态 */}
          if(response.status===403){connected=false;editMode(false);scheduleConnect(500);}
          throw new Error(result.error||'保存失败');
        }
        expected=result.hash;doc.dataset.bodyHash=result.hash;dirty=atStart!==revision;
        if(!dirty){try{localStorage.removeItem(draftKey)}catch(e){}}else rememberDraft();
        saveState(dirty?'已保存，仍有新改动':'已写回原文件');saveBtn.textContent='保存成功 ✓';saveBtn.classList.add('saved');
        saveViewState();
        if(dirty)queueAutoSave();return true;
      }catch(error){if(!external&&(handoffBusy||externalIsOpen))return false;dirty=true;rememberDraft();const rawMsg=(error&&error.message)||String(error||'');const msg=/timed?\s*out|abort|timeout|failed to fetch|networkerror|load failed/i.test(rawMsg)?'本机保存服务响应超时，稍后自动重试（草稿已保留）':rawMsg;saveState('未保存：'+msg,true);saveBtn.textContent='保存失败 ×';saveBtn.classList.add('error');queueAutoSave();return false;}
      finally{busy=false;saveBtn.disabled=!editable;}
    })();return await saveFlight;
  }
  function restoreDraft(){try{const draft=JSON.parse(localStorage.getItem(draftKey)||'null');if(draft&&draft.body&&draft.body!==cleanBody()){if(draft.expected===expected&&editable){replaceDocumentBody(draft.body);dirty=true;revision++;saveState('已恢复草稿');queueAutoSave();}else{latestRemote={body:doc.innerHTML,hash:expected};replaceDocumentBody(draft.body);expected=draft.expected;dirty=true;conflict=true;editMode(false);resolveBtn.hidden=false;saveState('本机有另一版本草稿，请核对原文件',true);}}}catch(e){}}

  async function pollState(){
    if(!connected||pollBusy||busy||handoffBusy)return;pollBusy=true;
    const pollSession=session;
    try{
      const response=await fetch(service+'/state',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:JSON.stringify({hash:expected,appearanceVersion,visible:!document.hidden,focused:document.hasFocus()&&!document.hidden}),signal:AbortSignal.timeout(8000)});
      const result=await response.json();if(pollSession!==session)return;
      if(!response.ok){if(response.status===403){rememberDraft();connected=false;editMode(false);scheduleConnect(500);return;}throw new Error(result.error||'同步连接中断');}
      applyRemoteAppearance(result.appearance);
      // Keep unsent selections after a transient network/embedded-browser failure.
      // A later successful state poll is the retry trigger, not another user click.
      if(appearanceDirty&&!appearanceFlight&&Date.now()>=appearanceRetryAt)await publishAppearance();
      externalIsOpen=!!result.externalOpen;
      if(result.transitionError){saveState('交接未保存：'+result.transitionError,true);editMode(false);return;}
      if(result.body!==undefined&&result.hash!==expected){
        if(dirty||composing||(editable&&document.activeElement===doc)){
          latestRemote=result;
          if(dirty)rememberDraft();
        }
        else{stopSpeak();replaceDocumentBody(result.body);expected=result.hash;doc.dataset.bodyHash=expected;revision++;model=null;buildOutline();enhanceB1Workpage();buildProgress();saveState('已同步最新原文件');}
      }
      const wasEditable=editable;editMode(result.editable);
      if(handoffDraft&&!result.transitionPending){
        if(result.hash===expected){try{localStorage.removeItem(draftKey)}catch(e){}handoffDraft=false;}
        else if(!externalIsOpen&&editable){restoreDraft();handoffDraft=false;}
      }
      if(!editable&&!conflict&&result.externalOpen)saveState('已在 Edge 窗口打开 · 侧栏只读同步中');
      else if(!wasEditable&&editable)saveState('独立窗口已关闭 · 侧栏可编辑');
      if(result.hotkeyError){readStatus.textContent=result.hotkeyError.startsWith('无法确认当前工具的侧栏')?'无法确认当前侧栏，请点击正文等待连接。\n为避免串页，暂不打开其他工具的页面。':result.hotkeyError;readStatus.title=result.hotkeyError;}
      if((result.commands||[]).includes('toggle-read'))speakBtn.click();
      if((result.commands||[]).includes('open-edge'))openEdge(true);
      if((result.commands||[]).includes('close-edge'))closeEdge();
      pollState.failures=0;
    }catch(error){
      pollState.failures=(pollState.failures||0)+1;
      if(pollState.failures>=4){rememberDraft();connected=false;editMode(false);saveState('只读 · 本机保存服务暂时无响应，草稿已保留；正在后台重连',true);scheduleConnect(3000);}
      else{rememberDraft();saveState('同步短暂波动 · 正在后台重试（可继续编辑）',true);}
    }
    finally{pollBusy=false;}
  }
  async function openEdge(fromHotkey=false){
    if(external||document.hidden)return;
    if(handoffBusy)return;
    handoffBusy=true;doc.contentEditable='false';
    rememberDraft();handoffDraft=true;saveState('正在打开 Edge 窗口，后台保存…');
    try{
      stopSpeak();
      if(appearanceSupported&&!await publishAppearance())throw new Error('风格尚未同步，暂不打开；请稍后重试');
      if(document.hidden)throw new Error('当前焦点已变化，请在目标工作页按 Alt+W');
      const response=await fetch(service+'/handoff-fast',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:JSON.stringify({expected,body:cleanBody(),appearance:appearanceSnapshot(),fromHotkey}),signal:AbortSignal.timeout(6000)});
      const result=await response.json();if(!response.ok||!result.ok)throw new Error(result.error||'Edge 打开失败');
      if(result.hash){expected=result.hash;doc.dataset.bodyHash=result.hash;dirty=false;}
      externalIsOpen=true;
      editMode(false);
      saveState('已在 Edge 窗口打开 · 侧栏只读同步中');
    }catch(error){
      saveState(error.message,true);
      editMode(true);
    }
    finally{handoffBusy=false;pollState();}
  }
  async function closeEdge(){
    if(closing)return;closing=true;
    if(!external){try{await fetch(service+'/request-close',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:'{}'});}finally{closing=false;}return;}
    try{
      if(appearanceSupported&&(appearanceDirty||appearanceFlight)){if(!await publishAppearance())throw new Error('风格尚未同步，暂不关闭；请稍后重试');}
      if((dirty||busy)&&!await saveHtml(true))throw new Error('未能保存，暂不关闭；草稿已保留');
      const response=await fetch(service+'/close-edge',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:'{}'});
      const result=await response.json();if(!response.ok||!result.ok)throw new Error(result.error||'关闭失败');
      saveState('已保存，关闭独立窗口并返回侧栏…');
    }catch(error){saveState(error.message,true);closing=false;}
  }
  function activatePage(){if(connected)fetch(service+'/activate',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:'{}'}).catch(()=>{});}
  doc.addEventListener('pointerdown',activatePage);doc.addEventListener('focusin',activatePage);topbar.addEventListener('pointerdown',activatePage);
  let lastBackgroundPoll=0;
  setInterval(()=>{if(document.hidden){if(Date.now()-lastBackgroundPoll<8000)return;lastBackgroundPoll=Date.now();}pollState();},external?700:1500);
  window.addEventListener('focus',()=>{activatePage();pollState();});
  document.addEventListener('visibilitychange',()=>{
    if(!document.hidden&&document.hasFocus())activatePage();
    pollState();
  });

  // ===== 连接服务：优先真实路径；内置预览拿不到路径(srcdoc/\\view)时用正文哈希桥接 =====
  let connectTries=0,connectBusy=false,connectTimer=0,lastService='';
  function scheduleConnect(delay){
    if(connectTimer)return;
    connectTimer=setTimeout(()=>{connectTimer=0;connect();},delay);
  }
  function showEditorLink(candidate,path){
    const url=new URL('/view',candidate);
    url.searchParams.set('file',path);
    editorLink.href=url.href;editorLink.hidden=false;
    saveState('文件预览 · 编辑请打开工作页');
  }
  if(!served&&currentFilePath())showEditorLink('http://127.0.0.1:18790',currentFilePath());
  async function connect(){
    if(connected||connectBusy)return;connectBusy=true;
    const pendingDraft=dirty?{expected,body:cleanBody()}:null;
    if(pendingDraft)rememberDraft();
    if(connectTimer){clearTimeout(connectTimer);connectTimer=0;}
    connected=false;editMode(false);saveBtn.disabled=true;
    if(!connectTries)saveState('连接本机服务…');
    let lastError='',receiverError='';
    function friendlyNetError(err){
      const raw=(err&&err.message)||String(err||'');
      return /timed?\s*out|abort|timeout|failed to fetch|networkerror|load failed/i.test(raw)?'本机保存服务响应超时，正在自动重连（草稿已保留）':raw;
    }
    // A served page stays with its receiver. A static preview uses the registered local receiver.
    const candidates=[/^http:\/\/127\.0\.0\.1:\d+$/.test(window.__workbenchService||'')
      ?window.__workbenchService:lastService||'http://127.0.0.1:18790'];
    async function identify(candidate){
      try{
        // 超时放宽到 3000ms，避免瞬时队列波动把活服务误判成离线。
        const hr=await fetch(candidate+'/health',{cache:'no-store',signal:AbortSignal.timeout(3000)});const h=await hr.json();
        if(hr.ok&&h.service==='ai-talkie-receiver'&&h.instanceId==='receiver-v1')return candidate;
        lastError='端口不是本地保存服务';
      }catch(error){lastError=friendlyNetError(error);}
      return null;
    }
    const primary=await identify(candidates[0]);
    const receivers=primary?[primary]:[];
    for(const candidate of receivers){
      let identified=false;
      try{
        identified=true;
        saveState('建立编辑和风格同步…');
        const payload={documentId,clientId,appearanceId,viewId:window.__workbenchViewId||clientId,external,ticket:window.__workbenchTicket||'',body:cleanBody(),preview:!served};
        const p=currentFilePath();
        if(p)payload.path=p;
        const sr=await fetch(candidate+'/session',{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:AbortSignal.timeout(20000)});
        const result=await sr.json();
        if(!sr.ok||!result.ok)throw new Error(result.error||'无法建立编辑会话');
        if(!served){
          showEditorLink(candidate,result.path);connectBusy=false;
          return;
        }
        service=candidate;lastService=candidate;session=result.session;connected=true;
        appearanceSupported=Object.prototype.hasOwnProperty.call(result,'appearance');
        draftKey='customer-workpage:'+result.path.toLowerCase()+':'+clientId;
        connectBusy=false;connectTries=0;pollState.failures=0;
        try{
          externalIsOpen=!!result.externalOpen;conflict=false;
          if(pendingDraft&&pendingDraft.body!==result.body){
            expected=pendingDraft.expected;dirty=true;
            if(result.hash!==expected){conflict=true;latestRemote=result;resolveBtn.hidden=false;}
          }else{expected=result.hash;dirty=false;if(!pendingDraft)replaceDocumentBody(result.body);}
          doc.dataset.bodyHash=expected;revision++;model=null;editMode(result.editable);buildOutline();
          saveState(conflict?'连接已恢复 · 原文件已有其他版本，当前改动仍在页面中':dirty?'连接已恢复 · 正在续存未保存改动':editable?'已连接，可编辑':result.externalOpen?'当前文件正在独立窗口编辑，侧栏同步显示':'连接已恢复，正在接回编辑');
          paintBg(current);if(!pendingDraft)restoreDraft();
          buildOutline();enhanceB1Workpage();buildProgress();applyRemoteAppearance(result.appearance);
          if(appearanceDirty||(!result.appearance&&!external))publishAppearance();
          if(dirty&&editable)queueAutoSave();
        }catch(uiError){saveState('已连接 · 页面组件更新失败：'+uiError.message,true);}
        pollState();return;
      }catch(e){lastError=friendlyNetError(e);if(identified)receiverError=lastError;}
    }
    connected=false;service='';session='';editMode(false);saveBtn.disabled=true;connectBusy=false;
    saveState(receiverError?'只读 · '+receiverError:'只读 · 未连接本机保存服务；可继续阅读，请启动本地服务或用服务地址打开',true);
    status.title=status.textContent+'\n诊断：'+(receiverError||lastError||'本地保存服务未启动');
    // 本地服务是开机自启的本地服务，随时可能就绪；页面绝不能"重试几次就永久放弃"
    // （原来 8 次约 3.6 分钟后就彻底躺平，这正是"每次开机后工作页一直连不上"的主因）。
    // 改为一直重试，间隔 5s→10s→20s→30s 封顶。
    connectTries++;
    scheduleConnect(Math.min(30000,5000*Math.pow(2,Math.min(connectTries,4)-1)));
  }
  // 系统联网状态恢复（开机后代理/VPN 就绪、NCSI 探测转正的典型场景）时立刻重连，
  // 不必等下一次退避计时。
  window.addEventListener('online',()=>{if(!connected){connectTries=0;scheduleConnect(500);}});

  buildOutline();
  enhanceB1Workpage();
  doc.addEventListener('beforeinput',e=>{if(!editable||handoffBusy)e.preventDefault();});
  doc.addEventListener('compositionstart',()=>{composing=true;clearTimeout(autoTimer);});
  doc.addEventListener('compositionend',()=>{composing=false;queueAutoSave();});
  doc.addEventListener('input',()=>{
    saveBtn.classList.remove('saved','error');if(!busy)saveBtn.textContent='保存覆盖';
    dirty=true;revision++;clearHl();
    if(reading&&!readPaused){
      pauseReading(true);
      resumeSrc='edit';
      resumeData={offset:selOffset()};
      readStatus.textContent='正文有改动 · 朗读已自动暂停';saveState('有未保存改动');
    }else{
      saveState('有未保存改动');
      if(readPaused){resumeSrc='edit';resumeData={offset:selOffset()};}
    }
    rememberDraft();
    clearTimeout(window.outlineDelay);window.outlineDelay=setTimeout(buildOutline,80);queueAutoSave();
  });
  window.addEventListener('pagehide',()=>{
    saveViewState();
    if(reading)stopSpeak();else duck(false);
    if(connected){rememberDraft();try{fetch(service+'/release',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json','X-Workbench-Session':session},body:JSON.stringify((dirty||busy)&&editable&&!composing?{expected,body:cleanBody()}:{})});}catch(e){}}
  });
  window.addEventListener('pageshow',()=>{if(session)pollState();});
  window.addEventListener('beforeunload',event=>{if(dirty||busy){event.preventDefault();event.returnValue='';}});
  saveBtn.addEventListener('click',()=>saveHtml(false));

  // ===== 朗读引擎 v2：单一全文 ReadModel 驱动 声音 / 高亮 / 进度条 / 跳转 =====
  const speakBtn=document.getElementById('speakBtn'),stopSpeakBtn=document.getElementById('stopSpeakBtn'),voiceSel=document.getElementById('voiceSel'),rateSel=document.getElementById('rateSel'),progEl=document.getElementById('progBar'),useNativeBtn=document.getElementById('useNativeBtn');
  let reading=false,readPaused=false,engine='server';
  let taskNo=0;                       // 递增任务号：所有异步回调先验号
  let model=null;                     // ReadModel：全文切分结果（nodes/base/total/segments/rev）
  let segIdx=-1;                      // 当前片段索引（永远相对全文）
  let resumeSrc=null,resumeData=null; // 'paused'|'caret'|'edit'|'progress'
  let audioEl=null,abortCtl=null,nativeVoice=null,overlayEl=null;
  let _selRaf=0;
  let useCssHl=('Highlight' in window)&&window.CSS&&CSS.highlights;

  function duck(on){
    // Reading uses normal audio mixing and never mutes other applications.
    return;
  }
  let ducked=false;

  function showNativeBtn(){if(useNativeBtn)useNativeBtn.hidden=false;}
  function hideNativeBtn(){if(useNativeBtn)useNativeBtn.hidden=true;}

  // —— 高亮：CSS Custom Highlight API（不动正文 DOM）+ ::highlight 样式；不支持时用 <main> 外覆盖层 ——
  function clearHl(){
    if(useCssHl){try{CSS.highlights.delete('tts-read')}catch(e){}}
    if(overlayEl)overlayEl.style.display='none';
    // 过渡期清理旧页遗留的 .tts-hl：先展开再移除，绝不丢文字
    document.querySelectorAll('.tts-hl').forEach(unwrap);
    if(doc.normalize)doc.normalize();
  }
  function makeRange(a,b){
    const m=ensureModel();
    const base=m.base,nodes=m.nodes;
    const find=(off)=>{
      let i=0;
      while(i+1<nodes.length&&base[i+1]<=off)i++;
      return {n:nodes[i],o:Math.min(off-base[i],nodes[i].nodeValue.length)};
    };
    const s=find(Math.max(0,a)),e=find(Math.min(b,m.total));
    const r=document.createRange();
    r.setStart(s.n,s.o);
    r.setEnd(e.n,e.o);
    return r;
  }
  function hlSeg(i,follow=true){
    clearHl();
    const m=ensureModel();
    if(i<0||i>=m.segments.length)return;
    const seg=m.segments[i];
    let range=null;
    try{range=makeRange(seg.a,seg.b);}catch(e){return;}
    if(useCssHl){
      try{CSS.highlights.set('tts-read',new Highlight(range));}
      catch(e){useCssHl=false;}
    }
    if(!useCssHl)showOverlay(range);
    if(follow)scrollToRange(range);
  }
  function showOverlay(range){
    if(!overlayEl){
      overlayEl=document.createElement('div');
      overlayEl.className='tts-overlay';
      document.body.appendChild(overlayEl);
    }
    overlayEl.replaceChildren();
    try{
      for(const r of range.getClientRects()){
        if(!r.width&&!r.height)continue;
        const d=document.createElement('div');
        d.className='tts-overlay-line';
        d.style.left=(r.left+window.scrollX)+'px';
        d.style.top=(r.top+window.scrollY)+'px';
        d.style.width=r.width+'px';
        d.style.height=r.height+'px';
        overlayEl.append(d);
      }
    }catch(e){}
    overlayEl.style.display=overlayEl.childNodes.length?'block':'none';
  }
  let manualBrowse=false;
  window.addEventListener('wheel',()=>{manualBrowse=true;},{passive:true});
  window.addEventListener('touchmove',()=>{manualBrowse=true;},{passive:true});
  window.addEventListener('keydown',event=>{if(['PageDown','PageUp','Home','End','ArrowDown','ArrowUp'].includes(event.key))manualBrowse=true;});
  function scrollToRange(range){
    if(manualBrowse)return;
    try{
      const rects=range.getClientRects();
      if(!rects.length)return;
      const mid=rects[Math.floor(rects.length/2)];
      if(!mid)return;
      const vh=window.innerHeight||800;
      const target=window.scrollY+mid.top-vh/2+mid.height/2;
      window.scrollTo({top:Math.max(0,target),behavior:'smooth'});
    }catch(e){}
  }

  // —— ReadModel：全文一次性切分，块边界强制断句 ——
  const BLOCK_SEL='h1,h2,h3,h4,h5,p,li,blockquote,pre,td,th,dt,dd,figcaption,.card,.warning';
  function buildModel(){
    const rev=revision;
    const nodes=[];
    const walker=document.createTreeWalker(doc,NodeFilter.SHOW_TEXT,{acceptNode(n){
      const v=n.nodeValue;
      if(!v||!v.trim())return NodeFilter.FILTER_REJECT;
      let el=n.parentElement;
      while(el&&el!==doc){
        if((el.classList&&(el.classList.contains('autosave-note')||el.classList.contains('tts-hl')||el.classList.contains('inline-copy-btn')))||(el.dataset&&el.dataset.ttsSkip==='true'))return NodeFilter.FILTER_REJECT;
        el=el.parentElement;
      }
      return NodeFilter.FILTER_ACCEPT;
    }});
    while(walker.nextNode())nodes.push(walker.currentNode);
    const base=[];let t=0;
    for(const n of nodes){base.push(t);t+=n.nodeValue.length;}
    const total=t;
    const blockOf=(node)=>{
      let el=node.parentElement;
      while(el&&el!==doc){
        if(el.matches&&el.matches(BLOCK_SEL))return el;
        el=el.parentElement;
      }
      return doc;
    };
    const ch=[];
    for(let i=0;i<nodes.length;i++){
      const s=nodes[i].nodeValue;
      for(let o=0;o<s.length;o++)ch.push({n:i,o});
    }
    const segments=[];
    let pendingMerge=null;   // 块边界处纯标点片段并入下一段，避免“单独一个句号”成为朗读单元
    const push=(a,b)=>{
      if(b<=a)return;
      let text='';
      for(let k=a;k<b;k++)text+=nodes[ch[k].n].nodeValue[ch[k].o];
      if(!text.trim())return;
      if(!/[0-9A-Za-z\u4e00-\u9fff]/.test(text)){
        pendingMerge={a:base[ch[a].n]+ch[a].o,text:text};
        return;
      }
      if(pendingMerge){
        segments.push({text:pendingMerge.text+text,a:pendingMerge.a,b:base[ch[b-1].n]+ch[b-1].o+1,len:(b-a)+pendingMerge.text.length});
        pendingMerge=null;
      }else{
        segments.push({text:text,a:base[ch[a].n]+ch[a].o,b:base[ch[b-1].n]+ch[b-1].o+1,len:b-a});
      }
    };
    let start=0,lastSoft=-1;
    let lastBlock=ch.length?blockOf(nodes[ch[0].n]):null;
    const SOFT_MIN=16,HARD_MAX=35;
    for(let k=0;k<ch.length;k++){
      const node=nodes[ch[k].n];
      const c=node.nodeValue[ch[k].o];
      const blockKey=blockOf(node);
      if(blockKey!==lastBlock){push(start,k);start=k;lastSoft=-1;lastBlock=blockKey;}
      if('。！？；'.indexOf(c)>=0){push(start,k+1);start=k+1;lastSoft=-1;}
      else if('，、：'.indexOf(c)>=0){
        if(k+1-start>=SOFT_MIN){push(start,k+1);start=k+1;lastSoft=-1;}
        else lastSoft=k+1;
      }
      else if(k+1-start>=HARD_MAX){
        if(lastSoft>start+1){push(start,lastSoft);start=lastSoft;lastSoft=-1;}
        else{push(start,k+1);start=k+1;lastSoft=-1;}
      }
    }
    push(start,ch.length);
    if(pendingMerge){
      segments.push({text:pendingMerge.text,a:pendingMerge.a,b:total,len:pendingMerge.text.length});
    }
    return {nodes:nodes,base:base,total:total,segments:segments,rev:rev};
  }
  function ensureModel(){
    if(!model||model.rev!==revision)model=buildModel();
    return model;
  }
  function segAt(off){
    const m=ensureModel();
    if(!m.segments.length)return -1;
    for(let i=0;i<m.segments.length;i++){
      if(off<m.segments[i].b)return i;
    }
    return m.segments.length-1;
  }
  // 选区 → 全文偏移：文本节点直接用 base+offset；元素节点按 DOM 边界找最近可读文本位置
  function selOffset(){
    const sel=window.getSelection();
    if(!sel||!sel.rangeCount)return null;
    const n=sel.anchorNode;
    if(!n||!doc.contains(n))return null;
    const m=ensureModel();
    try{
      const boundary=document.createRange();
      boundary.setStart(doc,0);
      if(n.nodeType===3){
        const s=Math.min(sel.anchorOffset||0,n.nodeValue.length);
        boundary.setEnd(n,s);
      }else{
        const s=Math.min(sel.anchorOffset||0,n.childNodes.length);
        if(s<n.childNodes.length)boundary.setEnd(n,s);
        else boundary.setEndAfter(n);
      }
      let total=0;
      for(let i=0;i<m.nodes.length;i++){
        const tNode=m.nodes[i];
        let pos;
        try{pos=boundary.comparePoint(tNode,tNode.nodeValue.length);}catch(e){pos=1;}
        if(pos<=0){total+=tNode.nodeValue.length;continue;}
        // 节点跨边界或在其后：取边界内的部分后停止
        try{
          const part=document.createRange();
          part.setStart(tNode,0);
          part.setEnd(boundary.endContainer,boundary.endOffset);
          total+=Math.max(0,Math.min(part.toString().length,tNode.nodeValue.length));
        }catch(e){}
        break;
      }
      return total;
    }catch(e){return null;}
  }

  // —— 进度条：永远代表全文（蓝=已读、黄=当前、灰=未读），点击跳转 ——
  function buildProgress(){
    progEl.replaceChildren();
    const m=ensureModel();
    if(!m.segments.length){progEl.style.display='none';return;}
    progEl.style.display='flex';
    m.segments.forEach((s,i)=>{
      const d=document.createElement('div');
      d.className='seg';
      d.style.flexGrow=String(Math.max(1,s.len));
      d.title='第'+(i+1)+'段';
      d.addEventListener('click',()=>jumpTo(i));
      progEl.append(d);
    });
  }
  function segState(i,state){
    const s=progEl.children[i];
    if(!s)return;
    s.classList.remove('cur','done');
    if(state)s.classList.add(state);
    if(state==='cur')s.style.setProperty('--p','0%');
  }
  function segFill(i,pct){
    const s=progEl.children[i];
    if(s)s.style.setProperty('--p',pct+'%');
  }
  function showPosition(i){
    segIdx=i;
    for(let n=0;n<progEl.children.length;n++)segState(n,n<i?'done':n===i?'cur':null);
    hlSeg(i);
  }
  function jumpTo(i){
    const m=ensureModel();
    if(i<0||i>=m.segments.length)return;
    if(reading&&!readPaused){
      (engine==='native'?startNative:startPlay)({type:'seg',idx:i});
    }else if(readPaused){
      resumeSrc='progress';
      resumeData={seg:i};
      showPosition(i);
      readStatus.textContent='已暂停 · 点继续从第'+(i+1)+'段开始';
    }
  }

  function zhVoices(){
    if(!window.speechSynthesis)return [];
    const v=speechSynthesis.getVoices()||[];
    return v.filter(x=>String(x.lang||'').toLowerCase().indexOf('zh')>=0||String(x.name||'').toLowerCase().indexOf('chinese')>=0);
  }
  function pickVoice(vs){
    return vs.find(x=>x.localService===true)||null;
  }
  function readyVoice(){
    return new Promise((res)=>{
      if(!window.speechSynthesis){res(null);return;}
      let vs=zhVoices();
      if(vs.length){res(pickVoice(vs));return;}
      let settled=false;
      const done=(v)=>{ if(settled)return; settled=true; clearTimeout(tm); res(v); };
      const tm=setTimeout(()=>done(null),600);
      speechSynthesis.onvoiceschanged=()=>{ const v2=zhVoices(); if(v2.length)done(pickVoice(v2)); };
      speechSynthesis.getVoices();
    });
  }

  function ttsRatePct(){ const v=parseFloat(rateSel.value)||1; return (v>=1?'+':'')+String(Math.round((v-1)*100))+'%'; }
  function voiceLabel(){
    const s=voiceSel.selectedOptions&&voiceSel.selectedOptions[0];
    return s?s.text:voiceSel.value;
  }
  async function srvSynth(text){
    // 不再用 navigator.onLine 做前置闸门：Windows 下它由系统联网状态(NLM/NCSI)驱动，
    // 开机后代理/VPN(Tailscale)/多网卡未就绪时会被误判为"离线"，而这里访问的是本机
    // 127.0.0.1 服务，与"是否联网"无关。真正需要联网的是服务端，让请求自己去试，
    // 失败了再由上层降级本机音色即可。
    if(!service)throw new Error('尚未连接本机保存服务');
    const r=await fetch(service+'/tts',{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({text:text,voice:voiceSel.value,rate:ttsRatePct()}),signal:AbortSignal.timeout(45000)});
    if(!r.ok){const detail=await r.json().catch(()=>({}));throw new Error(detail.error||'在线音色请求失败（'+r.status+'）');}
    return await r.arrayBuffer();
  }
  const audioCache=new Map();
  let lastSynthError='';
  function segBuf(i){
    const m=ensureModel();
    const seg=m.segments[i];
    const key=seg.text+'|'+voiceSel.value+'|'+rateSel.value;
    const hit=audioCache.get(key);
    if(hit!==undefined)return hit;
    const p=srvSynth(seg.text).then(
      buf=>{audioCache.set(key,buf);return buf;},
      error=>{lastSynthError=error.message||'在线音色请求失败';audioCache.delete(key);return null;});
    audioCache.set(key,p);
    return p;
  }
  function readPending(text){
    readStatus.textContent=text;
    readStatus.dataset.loading='true';readStatus.dataset.warning='false';
    speakBtn.setAttribute?.('aria-busy','true');
  }
  function playBuf(buf,task){
    return new Promise(res=>{
      const a=new Audio();
      let url='';
      try{url=URL.createObjectURL(new Blob([buf],{type:'audio/mpeg'}));}catch(e){res('error');return;}
      a.src=url;
      audioEl=a;
      const ac=new AbortController();
      abortCtl=ac;
      let done=false;
      const finish=v=>{
        if(done)return;done=true;
        if(abortCtl===ac)abortCtl=null;
        try{ac.signal.removeEventListener('abort',onAbort);}catch(e){}
        try{URL.revokeObjectURL(url);}catch(e){}
        a.onended=a.onerror=a.ontimeupdate=a.onplaying=null;
        if(audioEl===a)audioEl=null;
        res(v);
      };
      const onAbort=()=>{try{a.pause();}catch(e){}finish('stopped');};
      ac.signal.addEventListener('abort',onAbort);
      a.onended=()=>finish('ended');
      a.onerror=()=>finish('error');
      a.onplaying=()=>{
        if(task!==taskNo||!reading)return;
        readStatus.dataset.loading='false';
        readStatus.textContent='朗读中 '+(segIdx+1)+'/'+ensureModel().segments.length+'（'+voiceLabel()+'）';
      };
      a.ontimeupdate=()=>{
        if(task===taskNo&&isFinite(a.duration)&&a.duration>0){
          segFill(segIdx,Math.min(100,Math.round(a.currentTime/a.duration*100)));
        }
      };
      a.play().catch(()=>finish('error'));
    });
  }

  async function runServer(idx,task){
    const m=ensureModel();
    readPending('正在启动朗读引擎 · 即将开始朗读…');
    let next=segBuf(idx);
    for(let i=idx;i<m.segments.length;i++){
      if(task!==taskNo||!reading)return;
      segIdx=i;
      segState(i,'cur');
      readPending('正在准备第'+(i+1)+'/'+m.segments.length+'段语音 · 即将开始朗读…');
      const buf=await next;
      if(task!==taskNo||!reading)return;
      if(!buf){
        // 高质量语音失败：明确提示，绝不静默降级系统音
        taskNo++;
        reading=false;readPaused=false;
        stopAudio();duck(false);
        speakBtn.textContent='🔊 朗读';
        showNativeBtn();
        readStatus.textContent=(lastSynthError||'在线音色不可用（网络或服务故障）')+'。可手动选择本机音色，或 Alt+W 打开 Edge 后按 Ctrl+Shift+U；在线音色仍需联网。';
        readStatus.title=readStatus.textContent;
        return;
      }
      hlSeg(i);
      readPending('即将开始朗读第'+(i+1)+'/'+m.segments.length+'段…');
      next=(i+1<m.segments.length)?segBuf(i+1):null;
      const ended=await playBuf(buf,task);
      if(ended==='stopped'||task!==taskNo||!reading)return;
      if(ended==='error')readStatus.textContent='第'+(i+1)+'段播放失败，跳到下一段';
      segState(i,'done');
    }
    if(task===taskNo&&reading)stopSpeak();
  }
  function runNative(i,task,voice){
    return new Promise(res=>{
      const m=ensureModel();
      const rate=parseFloat(rateSel.value)||1;
      const step=()=>{
        if(task!==taskNo||!reading){res('stopped');return;}
        if(i>=m.segments.length){res('ended');return;}
        const seg=m.segments[i];
        if(!seg||!seg.text){i++;step();return;}
        segIdx=i;
        segState(i,'cur');
        hlSeg(i);
        readPending('本机音色准备中 · 即将开始朗读…');
        const ut=new SpeechSynthesisUtterance(seg.text);
        ut.voice=voice;ut.rate=rate;ut.lang=(voice&&voice.lang)||'zh-CN';
        const idx=i;
        ut.onstart=()=>{
          if(task!==taskNo||!reading)return;
          readStatus.dataset.loading='false';
          readStatus.textContent='（本机离线音色）朗读中 '+(idx+1)+'/'+m.segments.length;
        };
        ut.onend=()=>{if(task===taskNo)segState(idx,'done');i++;step();};
        ut.onerror=(e)=>{
          if(task!==taskNo||!reading){res('stopped');return;}
          if(e.error==='interrupted'||e.error==='canceled'){res('stopped');return;}
          segState(idx,'done');i++;step();
        };
        speechSynthesis.speak(ut);
      };
      step();
    });
  }

  function stopAudio(){
    try{if(window.speechSynthesis)speechSynthesis.cancel();}catch(e){}
    if(audioEl){try{audioEl.pause();audioEl=null;}catch(e){}}
    if(abortCtl){try{abortCtl.abort();}catch(e){}abortCtl=null;}
    clearHl();
  }
  // from: {type:'seg',idx} | {type:'offset',off} | undefined(=当前光标)
  function startPlay(from){
    manualBrowse=false;
    readPending('正在启动朗读引擎 · 即将开始朗读…');
    const task=++taskNo;
    stopAudio();
    const m=ensureModel();
    if(!m.segments.length){
      reading=false;readPaused=false;
      speakBtn.textContent='🔊 朗读';
      buildProgress();
      readStatus.textContent='没有可朗读的正文';
      return;
    }
    let idx;
    if(from&&from.type==='seg')idx=from.idx;
    else if(from&&from.type==='offset')idx=segAt(from.off);
    else{const off=selOffset();idx=segAt(off===null?0:off);}
    idx=Math.max(0,Math.min(idx,m.segments.length-1));
    reading=true;readPaused=false;engine='server';
    resumeSrc=null;resumeData=null;
    hideNativeBtn();
    speakBtn.textContent='⏸ 暂停';
    duck(true);
    buildProgress();
    showPosition(idx);
    runServer(idx,task);
  }
  // 用户主动选择的降级模式：系统音色，界面持续标明
  function startNative(from){
    manualBrowse=false;
    readPending('正在启动本机朗读引擎 · 即将开始朗读…');
    const task=++taskNo;
    stopAudio();
    const m=ensureModel();
    if(!m.segments.length){readStatus.textContent='没有可朗读的正文';return;}
    let idx;
    if(from&&from.type==='seg')idx=from.idx;
    else if(from&&from.type==='offset')idx=segAt(from.off);
    else{const off=selOffset();idx=segAt(off===null?0:off);}
    idx=Math.max(0,Math.min(idx,m.segments.length-1));
    reading=true;readPaused=false;engine='native';
    resumeSrc=null;resumeData=null;
    speakBtn.textContent='⏸ 暂停';
    duck(true);
    buildProgress();
    readPending('本机音色准备中 · 即将开始朗读…');
    readyVoice().then(v=>{
      if(task!==taskNo||!reading)return;
      if(!v){
        reading=false;readPaused=false;
        stopAudio();duck(false);
        speakBtn.textContent='🔊 朗读';
        readStatus.textContent='未找到本机中文离线音色。可按 Alt+W 打开 Edge 独立窗口，再按 Ctrl+Shift+U；断网时仍需可用本机音色，没有则恢复网络后再读。';
        readStatus.title=readStatus.textContent;
        return;
      }
      nativeVoice=v;
      segState(idx,'cur');
      runNative(idx,task,v).then(reason=>{if(reason==='ended'&&task===taskNo)stopSpeak();});
    });
  }
  function pauseReading(auto){
    if(!reading||readPaused)return;
    readPaused=true;
    taskNo++; // Invalidate synthesis callbacks even before an Audio object exists.
    resumeSrc='paused';
    const m=ensureModel();
    resumeData={seg:segIdx,offset:(m.segments[segIdx]||{a:0}).a};
    if(engine==='native'){try{speechSynthesis.pause()}catch(e){}}
    if(audioEl){try{audioEl.pause()}catch(e){}}
    if(abortCtl){try{abortCtl.abort()}catch(e){}}
    duck(false);
    speakBtn.textContent='▶ 继续';
    if(!auto)readStatus.textContent='已暂停 · 点继续从当前半句开始';
  }
  function resumeReading(){
    if(!reading||!readPaused)return;
    const src=resumeSrc||'paused';
    const play=engine==='native'?startNative:startPlay;
    if(src==='progress'){
      play({type:'seg',idx:resumeData?resumeData.seg:0});
    }else if(src==='caret'||src==='edit'){
      const off=selOffset();
      play({type:'offset',off:off===null?(resumeData?resumeData.offset:0):off});
    }else{
      play({type:'seg',idx:resumeData?resumeData.seg:0});
    }
  }
  function stopSpeak(){
    taskNo++;
    reading=false;readPaused=false;
    resumeSrc=null;resumeData=null;
    stopAudio();
    duck(false);
    hideNativeBtn();
    speakBtn.textContent='🔊 朗读';
    buildProgress();
    readStatus.textContent='';
  }

  speakBtn.addEventListener('click',()=>{
    if(!reading){startPlay();}
    else if(readPaused){resumeReading();}
    else{pauseReading(false);}
  });
  stopSpeakBtn?.addEventListener('click',stopSpeak);
  useNativeBtn.addEventListener('click',()=>startNative({type:'seg',idx:segIdx>=0?segIdx:0}));

  // 用户光标/点击 → 下一帧读取选区（避开点击过程旧位置）；工具栏点击不涉及正文
  function onUserSelection(){
    if(!reading)return;
    const off=selOffset();
    if(off===null)return;
    if(readPaused){
      resumeSrc='caret';
      resumeData={offset:off};
      const position=segAt(off);if(position>=0)showPosition(position);
      readStatus.textContent='已暂停 · 将从光标处继续';
      return;
    }
    const s=segAt(off);
    if(s<0||s===segIdx)return;
    (engine==='native'?startNative:startPlay)({type:'seg',idx:s});
  }
  document.addEventListener('selectionchange',()=>{
    if(!reading)return;
    cancelAnimationFrame(_selRaf);
    _selRaf=requestAnimationFrame(onUserSelection);
  });
  doc.addEventListener('pointerup',()=>{
    if(!reading)return;
    cancelAnimationFrame(_selRaf);
    _selRaf=requestAnimationFrame(onUserSelection);
  });

  // Alt+Q toggles the workpage player in both views; it does not remap Edge's native reader.
  window.addEventListener('keydown',(e)=>{
    if(e.altKey&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&e.key.toLowerCase()==='q'){
      e.preventDefault();
      if(!e.repeat)speakBtn.click();
    }
    if(e.altKey&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&e.key.toLowerCase()==='w'){
      e.preventDefault();if(!e.repeat){if(external)closeEdge();else openEdge();}
    }
    if(external&&e.key==='Escape'){e.preventDefault();if(!e.repeat)closeEdge();}
  });

  // 覆盖层（无 Custom Highlight API 的浏览器）随宽度变化重绘
  window.addEventListener('resize',()=>{
    if(!useCssHl&&reading&&segIdx>=0)hlSeg(segIdx,false);
  });

  var current='nuan';
  // The shared document snapshot outranks this browser profile's independent cache.
  // Do not render a cached/default skin even briefly before the inherited skin.
  if(window.__workbenchAppearance){
    applyRemoteAppearance(window.__workbenchAppearance);
  }else{
    try{const o=localStorage.getItem(OKEY);if(o){opac.value=o;document.documentElement.style.setProperty('--pa',(o/100).toFixed(2));}}catch(e){}
    try{current=localStorage.getItem(TKEY)||'nuan';}catch(e){}
    applyTheme(current);
  }
  buildProgress();
  restoreViewState();
  if(viewRestoring)window.addEventListener('load',restoreViewState,{once:true});
  speakBtn.title='Alt+Q 朗读 / 暂停 / 继续；所选音色需联网';
  voiceSel.title='高质量在线音色（需联网）';
  useNativeBtn.textContent='用本机音色';useNativeBtn.title='仅使用浏览器提供的本机中文音色（无需联网）';
  connect();
})();
