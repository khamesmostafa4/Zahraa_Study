// Browser-level regression test using the installed Chrome DevTools protocol.
// No external test dependencies, credentials, or real room/API connections.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const http = require('node:http');
const {spawn} = require('node:child_process');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const assets = path.resolve(__dirname, '../app/src/main/assets');
const chrome = process.argv[2];
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'ys-ui-'));
const server = http.createServer((req,res) => {
  const name = req.url === '/' ? 'index.html' : req.url.slice(1);
  if (!/^[a-z0-9.-]+$/.test(name)) { res.writeHead(404).end(); return; }
  const file = path.join(assets,name);
  if (!fs.existsSync(file)) { res.writeHead(404).end(); return; }
  res.setHeader('Content-Type',name.endsWith('.js')?'text/javascript; charset=utf-8':'text/html; charset=utf-8');
  res.end(fs.readFileSync(file));
});
let proc, ws;
async function test() {
  await new Promise(r => server.listen(0,'127.0.0.1',r));
  proc=spawn(chrome,['--headless=new','--no-sandbox','--disable-dev-shm-usage','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
  let port;
  for(let i=0;i<160;i++){
    const f=path.join(profile,'DevToolsActivePort');
    if(fs.existsSync(f)){port=fs.readFileSync(f,'utf8').split('\n')[0];break}
    if(proc.exitCode!==null)throw Error('Chrome exited before opening DevTools');
    await sleep(100);
  }
  assert(port,'Chrome did not start');
  const target=(await (await fetch('http://127.0.0.1:'+port+'/json/list')).json()).find(t=>t.type==='page');
  ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
  let seq=0;const pending=new Map(), errors=[];
  ws.onmessage=e=>{
    const m=JSON.parse(e.data);
    if(m.id){const p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p[1](Error(m.error.message)):p[0](m.result)}}
    else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text);
  };
  const send=(method,params={})=>new Promise((r,j)=>{let id=++seq;pending.set(id,[r,j]);ws.send(JSON.stringify({id,method,params}))});
  const run=async expression=>{
    const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
    if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
    return r.result.value;
  };
  await send('Page.enable');await send('Runtime.enable');
  const seed=()=>{
    window.Android={aiPost(){},hasSecret(){return true},lock(){},unlock(){},version(){return '0.23.0-preview'},ytGet(){},setReminder(){}};
    window.WebSocket=class{close(){}};
    if(!localStorage.getItem('user')){
      localStorage.setItem('user',JSON.stringify({name:'طالب',f:false}));
      localStorage.setItem('subjects',JSON.stringify([{id:'math',name:'الرياضيات واختبار مادة طويلة للغاية',exam:new Date().toISOString().slice(0,10)}]));
      localStorage.setItem('stats',JSON.stringify({days:{[new Date().toLocaleDateString('en-CA')]:45},count:3}));
      localStorage.setItem('seenv',JSON.stringify('0.23.0'));
    }
  };
  await send('Page.addScriptToEvaluateOnNewDocument',{source:'('+seed.toString()+')()'});
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await send('Page.navigate',{url:'http://127.0.0.1:'+server.address().port+'/'});
  let ready=false;
  for(let i=0;i<100;i++){
    if(await run("!!document.getElementById('welcome')?.textContent.includes('طالب') && !!document.querySelector('#files .subject')")){ready=true;break}
    await sleep(100);
  }
  assert(ready,'Application failed to boot');
  assert(await run("document.getElementById('storageWarning').hidden"),'Storage warning at boot');
  const click=sel=>run('document.querySelector('+JSON.stringify(sel)+').click(); true');
  const visible=sel=>run('!!document.querySelector('+JSON.stringify(sel)+')?.getClientRects().length');
  assert(await visible('#free'));
  assert(await run("document.getElementById('todaystudy').textContent.includes('45')"));
  for(const theme of ['light','dark']){
    await click('#burger');await click('[data-th="'+theme+'"]');await click('#menuclose');await sleep(260);
    for(const width of [320,390,768]){
      await send('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:true});
      for(const tab of ['home','subjects','planner','room','chat']){
        await click('[data-t="'+tab+'"]');
        const result=await run(`(() => {
          const home=document.querySelector('main'),nav=document.querySelector('#nav');
          return {tab:home.dataset.tab,active:nav.querySelector('[aria-pressed=true]').dataset.t,
            visible:[...home.querySelectorAll(':scope > [data-screen]')].filter(e=>e.getClientRects().length).map(e=>e.dataset.screen),
            width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
            tabs:[...nav.querySelectorAll('button')].filter(e=>!e.hidden).map(e=>e.getBoundingClientRect().width)};
        })()`);
        assert.equal(result.tab,tab);assert.equal(result.active,tab);
        assert(result.visible.length && result.visible.every(x=>x===tab),JSON.stringify(result));
        assert(result.scroll<=result.width+1,`Horizontal overflow at ${width}/${theme}/${tab}: ${JSON.stringify(result)}`);
        assert(result.tabs.every(w=>w>=44),'Navigation targets too small');
      }
    }
  }
  await click('[data-t="subjects"]');
  await click('#files .subject summary');
  assert(await visible('.subject .subbody'));
  await click('#subtoggle');
  await run("document.getElementById('subname').value='برمجة';true");await click('#subgo');
  assert(await run("JSON.parse(localStorage.getItem('subjects')).some(s=>s.name==='برمجة')"));
  await click('[data-t="planner"]');
  await run("document.getElementById('tasktext').value='راجع المحاضرة';true");await click('#taskadd');
  assert(await run("JSON.parse(localStorage.getItem('tasks')).some(t=>t.text==='راجع المحاضرة')"));
  await click('#tasks input');assert(await run("JSON.parse(localStorage.getItem('tasks'))[0].done"));
  await click('[data-t="home"]');await click('#free');assert(await visible('#focus'));assert(!(await visible('#home')));
  await click('#stopbtn');await click('#cbtns button:nth-child(2)');assert(await visible('#home'));
  assert(await run("document.getElementById('storageWarning').hidden"));
  assert.deepEqual(errors,[]);
  console.log('PASS: browser boot, 5 tabs, RTL layouts at 320/390/768px in light/dark, subject and task persistence, timer and settings.');
}
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{
  ws?.close();proc?.kill();server.close();setTimeout(()=>{try{fs.rmSync(profile,{recursive:true,force:true})}catch{}},500);
});
