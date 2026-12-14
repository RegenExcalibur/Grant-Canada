// SPDX-License-Identifier: Apache-2.0
// Bounded real browser QA on isolated loopback instance; no external navigation or real personal data.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {setTimeout as sleep} from 'node:timers/promises';
const home='http://127.0.0.1:8765/';
const profile=await mkdtemp(join(tmpdir(),'civitas-qa-'));
let app,chrome,ws,seq=0,results=[],exceptions=[];
const pending=new Map();
function report(name,pass,detail){results.push({name,pass,detail});console.log('QA_RESULT '+JSON.stringify(results.at(-1)));}
async function until(fn){for(let i=0;i<100;i++){try{const v=await fn();if(v)return v;}catch{}await sleep(100);}throw Error('bounded readiness timeout');}
function call(method,params={}){return new Promise((resolve,reject)=>{const id=++seq;const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout '+method));},5000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});}
async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error('browser expression failed');return r.result.value;}
async function navigate(url){await call('Page.navigate',{url});await until(async()=>await evaluate('document.readyState==="complete" && location.href==='+JSON.stringify(url)));await sleep(100);}
async function click(selector){const p=await evaluate('(()=>{const e=document.querySelector('+JSON.stringify(selector)+');if(!e) return null;e.scrollIntoView({block:"center"});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()');if(!p)throw Error('missing selector '+selector);await call('Input.dispatchMouseEvent',{type:'mousePressed',x:p[0],y:p[1],button:'left',clickCount:1});await call('Input.dispatchMouseEvent',{type:'mouseReleased',x:p[0],y:p[1],button:'left',clickCount:1});}
async function select(selector,value){await evaluate('(()=>{const e=document.querySelector('+JSON.stringify(selector)+');e.value='+JSON.stringify(value)+';e.dispatchEvent(new Event("change",{bubbles:true}));})()');}
async function loaded(test){await until(()=>evaluate(test));}
try{
 app=spawn('python3',['-B','-m','civitas.demo_web'],{stdio:['ignore','pipe','pipe']});
 app.stderr.on('data',d=>process.stderr.write(d));
 await until(async()=> (await fetch(home)).ok);
 chrome=spawn('google-chrome',['--headless','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
 const port=await until(async()=>Number((await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]));
 const target=await until(async()=> (await (await fetch('http://127.0.0.1:'+port+'/json/list')).json()).find(t=>t.type==='page'));
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});});
 ws.addEventListener('message',e=>{const d=JSON.parse(e.data);if(d.method==='Runtime.exceptionThrown')exceptions.push('runtime exception');if(d.id&&pending.has(d.id)){const p=pending.get(d.id);pending.delete(d.id);clearTimeout(p.timer);d.error?p.reject(Error(d.error.message)):p.resolve(d.result);}});
 await call('Page.enable');await call('Runtime.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:1280,height:800,deviceScaleFactor:1,mobile:false});
 await navigate(home);
 report('homepage',await evaluate('document.querySelectorAll("article[data-discovery]").length===8 && document.body.innerText.includes("No verified current programmes")'),'8 cards and zero-current notice');
 await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 report('keyboard_first_focus',await evaluate('document.activeElement.classList.contains("skip")'),await evaluate('document.activeElement.outerHTML.slice(0,160)'));
 await click('#local-search');await call('Input.insertText',{text:'scholarship'});await loaded('document.querySelector("#local-count").textContent==="2"');
 report('local_search',await evaluate('document.querySelectorAll("article[data-discovery]:not([hidden])").length===2 && location.search===""'),'typed search stays in browser');
 await navigate(home);await select('#jurisdiction','alberta');await click('main > form button');await loaded('location.search.includes("jurisdiction=alberta") && document.querySelectorAll("article[data-discovery]").length===2');
 report('jurisdiction_filter',true,'form submission returns two Alberta references');
 await click('header a');await loaded('document.documentElement.lang==="fr"');
 report('language_switch',true,'French page reached');
 report('language_preserves_filter',await evaluate('document.querySelector("#jurisdiction").value==="alberta"'),'expected jurisdiction retention');
 await navigate(home+'?category=education');await select('#scenario-study','yes');await click('article form button');await loaded('document.body.innerText.includes("Potentially eligible (fictional)")');
 report('assessment_submission',true,'actual signed synthetic backend returned result');
 report('assessment_preserves_filter',await evaluate('document.querySelector("#category").value==="education"'),'expected category retention');
 report('assessment_preserves_selection',await evaluate('document.querySelector("#scenario-study").value==="yes"'),'expected scenario selection retention');
 await navigate(home+'?programme=study&scenario=unknown');
 report('unknown_result',await evaluate('document.querySelector(".result").innerText.includes("Additional information required") && document.querySelector(".result").innerText.toLowerCase().includes("enrolment evidence")'),'unknown plus checklist');
 await navigate(home+'?utm_source=chatgpt.com');
 report('tracking_link_recovery',await evaluate('!!document.querySelector("a[href=\"/\"]") || document.querySelectorAll("article").length===8'),'expected recovery navigation or harmless metadata handling');
 await navigate(home+'?passport=synthetic_probe');
 report('prohibited_parameter',await evaluate('document.body.innerText.includes("Invalid request")'),'synthetic unexpected field rejected');
 await navigate(home);
 const links=await evaluate('[...document.querySelectorAll("article a[href]")].map(a=>({name:a.textContent,href:a.href}))');
 console.log('QA_LINKS '+JSON.stringify(links));
 report('link_labels_distinguishable',new Set(links.map(x=>x.name)).size===links.length,'expected destination-specific labels');
 for(const width of [390,320]){
  await call('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:false});await sleep(150);
  const dimensions=await evaluate('({viewport:innerWidth,document:document.documentElement.scrollWidth})');
  report('mobile_no_horizontal_overflow_'+width,dimensions.document<=dimensions.viewport,dimensions);
 }
 report('runtime_exceptions',exceptions.length===0,exceptions.length);
 console.log('QA_SUMMARY '+JSON.stringify({passed:results.filter(x=>x.pass).length,failed:results.filter(x=>!x.pass).length,total:results.length}));
 if(results.some(x=>!x.pass))process.exitCode=1;
}catch(e){console.error('QA_INCOMPLETE '+e.message);process.exitCode=2;}
finally{if(ws)ws.close();if(chrome)chrome.kill();if(app)app.kill();await sleep(500);await rm(profile,{recursive:true,force:true}).catch(()=>{});}
