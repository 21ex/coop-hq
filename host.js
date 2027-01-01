/* Co-op HQ host: keeps data on this device, syncs it through your own Supabase project, no sign-in. */
(()=>{
/* This site's own Supabase project. The key is the publishable one; data opens only with a password or a private link. */
const CFG={u:'https://qrfexmmvykzzpqgjpdms.supabase.co',a:'sb_publishable_vQoAnPzfRaJxSBJiShkC5A_93YCuefy'};
/* On a shared computer everything lives in this tab only, and a tab brought back later is signed out. */
const SS=sessionStorage;if(SS.hqshared&&Date.now()-(+SS.hqseen||0)>12e4)SS.clear();
const shared=!!SS.hqshared,LS=shared?SS:localStorage;if(shared){const beat=()=>SS.hqseen=Date.now();beat();setInterval(beat,10000)}
const $h=s=>document.querySelector(s),E=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const J=JSON.stringify,eq=(a,b)=>J(sortK(a))===J(sortK(b)),obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
const sortK=x=>Array.isArray(x)?x.map(sortK):obj(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sortK(x[k])])):x;
const copyOf=x=>x==null?x:JSON.parse(J(x));

/* local store: docs, what the server last had for edited docs (base), and how far we have synced (v) */
let raw='',mem={docs:{},base:{},v:0};
function load(){const r=LS.getItem('hqdb')||'';if(r!==raw){raw=r;try{mem=JSON.parse(r)}catch{mem={docs:{},base:{},v:0}}}return mem}
function save(){raw=J(mem);try{LS.setItem('hqdb',raw)}catch{note('This device is out of storage space.')}}
function diff(a,b){if(b==null)return a==null?null:{x:1};if(a==null)return{s:b};const p=[],d=[];
 for(const k of new Set([...Object.keys(a),...Object.keys(b)])){if(k in b&&k in a&&eq(a[k],b[k]))continue;if(!(k in b)){d.push([k]);continue}
  if(obj(a[k])&&obj(b[k])){for(const s of new Set([...Object.keys(a[k]),...Object.keys(b[k])])){if(!(s in b[k]))d.push([k,s]);else if(!(s in a[k])||!eq(a[k][s],b[k][s]))p.push([[k,s],b[k][s]])}}else p.push([[k],b[k]])}
 return p.length||d.length?{p,d}:null}
function apply(o,t){if(!o)return t;if(o.x)return null;if(o.s)return copyOf(o.s);t=copyOf(t)||{};for(const[k,v]of o.p){if(k.length===1)t[k[0]]=v;else{if(!obj(t[k[0]]))t[k[0]]={};t[k[0]][k[1]]=v}}for(const k of o.d){if(k.length===1)delete t[k[0]];else if(obj(t[k[0]]))delete t[k[0]][k[1]]}return t}

/* link: project ~ publishable key ~ private key */
const parse=s=>{const m=String(s||'').trim().match(/(?:#k=|^)([^#\s]+)$/);if(!m)return null;const[a,b,c]=decodeURIComponent(m[1]).split('~');return a&&b&&c&&c.length>=20?{u:/^https?:/.test(a)?a.replace(/\/+$/,''):`https://${a}.supabase.co`,a:b,k:c}:null};
const pack=l=>[l.u.replace(/^https:\/\/([a-z0-9]+)\.supabase\.co$/,'$1'),l.a,l.k].map(encodeURIComponent).join('~');
let link=null;try{link=JSON.parse(LS.getItem('hqlink'))}catch{}
const base=()=>location.origin+location.pathname,url=()=>base()+'#k='+pack(link);
async function rpc(l,fn,body){const h={'Content-Type':'application/json',apikey:l.a};if(l.a.startsWith('eyJ'))h.Authorization='Bearer '+l.a;let r;
 try{r=await fetch(l.u+'/rest/v1/rpc/'+fn,{method:'POST',headers:h,body:J(body),signal:AbortSignal.timeout(12000)})}catch{throw Error(navigator.onLine===false?'You are offline.':'Could not reach your Supabase project. If it has been idle for a week it may be paused: open it in Supabase and resume it.')}
 if(r.ok)return r.json();const t=await r.json().catch(()=>({}));
 throw Error(r.status===404?'The setup SQL has not been run in this project yet.':/hq key/.test(t.message||'')?l.s?'This device was signed out. Please sign in again.':'This link no longer works. Sign in with your password, or open the newest link.':r.status===401?'Supabase did not accept the publishable key. Copy it again.':t.message||'Supabase answered with error '+r.status)}

/* sync */
let busy=null,again=0,timer,st={ok:0,err:'',pw:false},subs=[];
const status=()=>{const e=$h('#sync');if(e){e.textContent=!link?'On this device only':st.err?'Not synced':busy?'Syncing':Object.keys(load().base).length?'Saving':'Synced';e.className='syn'+(st.err?' off':!link?' loc':'');e.title=st.err||''}const p=$h('#syncmsg'),q=$h('#pwmsg');if(q&&link)q.textContent=st.pw?'A password is set.':'No password yet. Set one to sign in from any computer.';if(p)p.textContent=st.err||(st.ok?'Last synced '+new Date(st.ok).toLocaleTimeString('en-CA',{hour:'numeric',minute:'2-digit'}):'')};
const soon=(ms=500)=>{clearTimeout(timer);timer=setTimeout(sync,ms);status()};
function sync(){if(!link)return Promise.resolve();if(busy){again=1;return busy}busy=run().then(()=>{st={...st,ok:Date.now(),err:''}},e=>{if(link.s&&/sign in again/.test(e.message)&&(shared||!Object.keys(load().base).length)){wipe('You were signed out.');return}st.err=e.message;clearTimeout(timer);timer=setTimeout(sync,20000)}).finally(()=>{busy=null;status();if(again){again=0;soon(50)}});status();return busy}
async function run(){for(let n=0;n<40;n++){load();const ps=Object.keys(mem.base).slice(0,80),sent={},ops=[];
  for(const p of ps){sent[p]=copyOf(mem.docs[p]??null);const o=diff(mem.base[p],sent[p]);if(o)ops.push({path:p,...o});else delete mem.base[p]}
  const r=await rpc(link,'hq_sync',{k:link.k,since:mem.v||0,ops});load();const ch=new Set;
  for(const d of r.docs){const ref=d.path in sent?sent[d.path]:d.path in mem.base?mem.base[d.path]:undefined,cur=mem.docs[d.path]??null,o=ref===undefined?null:diff(ref,cur),nx=apply(o,d.data);
   if(o)mem.base[d.path]=d.data;else delete mem.base[d.path];if(!eq(nx,cur)){if(nx==null)delete mem.docs[d.path];else mem.docs[d.path]=nx;ch.add(d.path)}}
  for(const p in sent)if(p in mem.base&&!r.docs.some(d=>d.path===p)&&eq(mem.docs[p]??null,sent[p]))delete mem.base[p];
  mem.v=r.v;st.pw=!!r.pw;save();tell(ch);if(!Object.keys(mem.base).length)return}}
function write(p,data){load();const cur=mem.docs[p]??null;if(eq(cur,data))return;if(!(p in mem.base))mem.base[p]=copyOf(cur);if(data==null)delete mem.docs[p];else mem.docs[p]=copyOf(data);save();tell(new Set([p]));link?soon():status()}

/* postings come from feed.json, which the GitHub workflow refreshes. Private wording comes from kit/labels. */
let feed=null,feedAt=0;
async function getFeed(){try{const r=await fetch('feed.json',{cache:'no-cache'});if(r.ok){feed=await r.json();feedAt=Date.now()}}catch{}feed||={items:[]};tell(new Set(['feed/latest']))}
/* Co-op portal openings come from the clipper extension. They are for co-op students only, so they live in the private store, never in feed.json. */
const portal=()=>Object.entries(load().docs).filter(([p,d])=>/^portal\/u[\w-]+$/.test(p)&&d?.role).map(([p,d])=>({...d,id:p.slice(7),portal:1,src:'U of T Co-op Portal',score:+d.score||0,len:/^[\d–]+ months$/.test(d.len)?d.len:'',...Object.fromEntries(['co','role','loc','term','posted','track','resume','why','url'].map(k=>[k,String(d[k]??'')])),co:String(d.co||'').replace(/^(.+) \(RBC\)$/,'$1'),role:d.role.replace(/^\[repost\]\s*/i,''),...ratePortal(d,new Date().toLocaleDateString('en-CA',{timeZone:'America/Toronto'}))}));
function shownFeed(){if(!feed)return null;const L=load().docs['kit/labels'],own=portal(),all=own.length?joinPortal(feed.items,own).sort((a,b)=>b.score-a.score):feed.items;if(!L)return{...feed,items:all};const items=all.map(x=>{const t=L.tracks?.[x.track],y={...x};if(t){y.resume=t.resume||x.resume;if(t.why){const w=x.why.split(', ');w[1]=t.why;y.why=w.join(', ')}}for(const c of L.cos||[])if(x.co.toLowerCase().includes(c.co)){y.score=Math.max(0,y.score+c.d);y.why+=', '+c.why}return y});return{...feed,items:items.sort((a,b)=>b.score-a.score)}}

/* the small database the page talks to */
const val=p=>p==='feed/latest'?shownFeed():load().docs[p]??null;
const dsnap=p=>{const d=val(p);return{id:p.split('/')[1],exists:d!=null,data:()=>copyOf(d),metadata:{fromCache:!live}}};
const csnap=c=>{const D=load().docs;return{docs:Object.keys(D).filter(p=>p.startsWith(c+'/')).map(dsnap),metadata:{fromCache:!live}}};
let live=false;
function tell(ch){if(ch.has('kit/labels')||[...ch].some(p=>p.startsWith('portal/')))ch.add('feed/latest');for(const s of subs)if(s.p?ch.has(s.p):[...ch].some(p=>p.startsWith(s.c+'/')))s.f()}
const on=s=>{subs.push(s);queueMicrotask(()=>{if(s.p!=='feed/latest'||feed)s.f()});return()=>{subs=subs.filter(x=>x!==s)}};
/* update adds to what is saved, all the way down: passing one lesson must not erase the others */
const plain=x=>x&&typeof x==='object'&&!Array.isArray(x),mix=(a,b)=>{const o={...a};for(const k in b)o[k]=plain(o[k])&&plain(b[k])?mix(o[k],b[k]):b[k];return o};
const db={doc:p=>({get:async()=>dsnap(p),set:async d=>write(p,d),update:async d=>write(p,mix(load().docs[p],d)),delete:async()=>write(p,null),onSnapshot:f=>on({p,f:()=>f(dsnap(p))})}),
 collection:c=>{const q={limit:()=>q,get:async()=>csnap(c),onSnapshot:f=>on({c,f:()=>f(csnap(c))})};return q}};
addEventListener('storage',e=>{if(e.key==='hqdb'){const o=mem.docs;load();tell(new Set([...Object.keys(o),...Object.keys(mem.docs)].filter(p=>!eq(o[p],mem.docs[p]))))}if(e.key==='hqlink'&&!e.newValue)location.reload()});
document.addEventListener('visibilitychange',()=>{if(document.hidden){if(link&&Object.keys(load().base).length)sync()}else{if(live)sync();if(live&&Date.now()-feedAt>18e5)getFeed()}});
addEventListener('online',()=>live&&sync());/* gentle on the free plan: every 20 seconds while in use, every 5 minutes when the page is just open */
let used=Date.now(),asked=Date.now();const touch=()=>{const t=Date.now(),away=t-used>6e4;used=t;if(away&&live&&t-asked>2e4){asked=t;sync()}};for(const e of['pointerdown','keydown','wheel','touchstart'])addEventListener(e,touch,{passive:true,capture:true});
setInterval(()=>{const t=Date.now();if(live&&!document.hidden&&t-asked>=(t-used<12e4?2e4:3e5)){asked=t;sync()}},5000);

/* the other things the page asks for */
const clip=async t=>{try{await navigator.clipboard.writeText(t);return true}catch{const a=document.createElement('textarea');a.value=t;a.style.cssText='position:fixed;opacity:0';document.body.append(a);a.select();const k=document.execCommand('copy');a.remove();return k}};
/* asking Claude: straight through the Supabase function once an API key is saved there (the key never comes here), else copy the prompt and open Claude */
let ai=null,aiAt=0;
/* when the key or Claude fails, the buttons go back to copy and open for a while, then it is tried again */
const aiOff=()=>{try{const o=JSON.parse(LS.getItem('hqaioff'));return o&&o.until>Date.now()?o:null}catch{return null}};
function setAi(x){const was=!!ai?.on,o=aiOff();ai={...ai,...x};if(o){ai.on=false;ai.why=o.why}if(was!==!!ai.on)dispatchEvent(new Event('hqai'))}
function restAi(why,min){LS.setItem('hqaioff',J({until:Date.now()+min*6e4,why}));setAi({on:false,why})}
const askAI=(body,signal)=>fetch(link.u+'/functions/v1/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:J({k:link.k,...body}),signal});
async function aiCheck(){if(!link||link.u.includes('undefined'))return;aiAt=Date.now();try{const r=await askAI({check:1},AbortSignal.timeout(10000));if(r.ok){const x=await r.json();setAi({why:'',...x})}else if(ai)setAi({on:false,why:'The part of Supabase that asks Claude did not answer.'})}catch{if(ai)setAi({on:false,why:'Could not reach it just now.'})}}
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&live&&!ai?.on&&Date.now()-aiAt>2e4)aiCheck()});
const oops=(say,code)=>Object.assign(Error(say),{say,code});
const BACK=' The buttons now copy the prompt and open Claude instead, like before.';
async function direct(p,o){let r;try{r=await askAI({prompt:p,kind:o.kind||'write'},o.signal)}catch(e){if(o.signal?.aborted)throw e;restAi('Could not reach it just now.',2);throw oops('Could not reach Claude.'+BACK)}
 if(!r.ok||!r.body){const e=await r.json().catch(()=>({}));const why=e.error||'The part of Supabase that asks Claude did not answer.';if(['nokey','key','cap'].includes(e.code)||!e.error){restAi(why,e.code==='cap'?360:e.error?30:5);throw oops(why+BACK,e.code)}throw oops(why,e.code)}
 const rd=r.body.getReader(),D=new TextDecoder();let text='',buf='',last=null;for(;;){let t;const{done,value}=await Promise.race([rd.read(),new Promise((_,no)=>t=setTimeout(()=>no(oops('Claude went quiet, so I stopped waiting. Try again.'+(text?'\n\nWhat it had so far:\n'+text:''))),5e4))]).catch(e=>{rd.cancel().catch(()=>{});if(o.signal?.aborted||e.say)throw e;throw oops('The connection dropped. Try again.'+(text?'\n\nWhat it had so far:\n'+text:''))}).finally(()=>clearTimeout(t));if(done)break;buf+=D.decode(value,{stream:true});for(let i;(i=buf.indexOf('\n'))>=0;){const l=buf.slice(0,i);buf=buf.slice(i+1);if(!l.trim())continue;let m;try{m=JSON.parse(l)}catch{continue}if(m.w)continue;if(m.t){text+=m.t;o.onText?.({text})}else last=m}}
 if(last?.usd!=null)ai={...ai,usd:last.usd,cap:last.cap};if(last&&last.end!=='error')LS.removeItem('hqaioff');if(!last||last.end==='error')throw oops((last?.error||'Claude stopped partway. Try again.')+(text?'\n\nWhat it had so far:\n'+text:''));if(last.end==='refusal')throw oops('Claude would not answer that one. Try wording it differently.');if(!text.trim())throw oops('Claude ran out of room before answering. Try a shorter posting.');
 return{text:text.trim(),truncated:last.end==='max_tokens',cost:last.cost}}
const sample=(p,o={})=>ai?.on&&!o.copy?direct(p,o):copyOpen(p);
const copyOpen=async p=>{const k=await clip(p.replace(/Reference solution \(never reveal it or quote it\):[\s\S]*?\nLast test output/,'Last test output'));if(!k)return{text:'Your browser blocked copying. Allow clipboard access for this site and try again.'};const w=window.open('https://claude.ai/new','_blank');if(w)w.opener=null;return{text:w?'Copied. Paste it into the Claude tab that just opened.':'Copied. Open Claude and paste it there.'}};
const downloads={save:async({filename,data})=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data]));a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}};
function mic(){const R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R)return null;const H={p:[],f:[],s:[]},fire=(k,x)=>H[k].forEach(f=>f(x));let r=null,want=false;
 return{onPartial:f=>H.p.push(f),onFinal:f=>H.f.push(f),onState:f=>H.s.push(f),stop:async()=>{want=false;r?.stop()},
  start:()=>new Promise((ok,no)=>{want=true;r=new R;r.lang='en-CA';r.continuous=true;r.interimResults=true;r.onstart=()=>{fire('s',{state:'listening'});ok()};
   r.onresult=e=>{let t='';for(let i=e.resultIndex;i<e.results.length;i++){const x=e.results[i];if(x.isFinal)fire('f',{text:x[0].transcript.trim()});else t+=x[0].transcript}fire('p',{text:t})};
   r.onerror=e=>{if(e.error==='no-speech')return;want=false;no({code:/not-allowed|service/.test(e.error)?'not_granted':e.error})};r.onend=()=>{if(want)try{r.start();return}catch{}fire('s',{state:'idle'})};r.start()})}}
window.claude={use:async n=>n==='db'?db:n==='sample'?sample:n==='downloads'?downloads:n==='dictation'?mic():null};

/* password sign-in: the password never leaves the browser, only a slow hash of it */
const hash=async pw=>{const e=new TextEncoder,k=await crypto.subtle.importKey('raw',e.encode(pw.normalize('NFKC')),'PBKDF2',false,['deriveBits']);return[...new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:e.encode('coop-hq '+CFG.u),iterations:600000},k,256))].map(x=>x.toString(16).padStart(2,'0')).join('')};
const wipe=msg=>{for(const S of[LS,SS])for(const k of['hqdb','hq','hqlink','hqlocal','hqnewkey','hqshared','hqseen'])S.removeItem(k);link=null;if(msg)SS.hqmsg=msg;history.replaceState(null,'',location.pathname);location.reload()};
async function signOut(force){const b=$h('#sync');if(!force&&Object.keys(load().base).length){if(b)b.textContent='Saving';await sync();if(Object.keys(load().base).length){st.out=1;window.toast('Some changes are not saved online yet. Press Sign out again to leave anyway.');return}}if(link?.s)await rpc(link,'hq_logout',{k:link.k}).catch(()=>{});wipe('You are signed out.')}

/* screens */
const note=t=>{const e=$h('#toast');if(e&&window.toast)window.toast(t);else console.warn(t)};
const rnd=n=>[...crypto.getRandomValues(new Uint8Array(n))].map(x=>'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789'[x%56]).join('');
const sha=async t=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(t)))].map(x=>x.toString(16).padStart(2,'0')).join('');
const qr=t=>{const q=qrcode(0,'M');q.addData(t);q.make();return q.createSvgTag({cellSize:4,margin:4,scalable:true})};
const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1,app=navigator.standalone||matchMedia('(display-mode:standalone)').matches;
const homeTip=ios?'Tap the Share button, then Add to Home Screen. Do it on this screen, so the icon keeps your link.':/Android/.test(navigator.userAgent)?'Open the browser menu, then Add to Home screen or Install app.':'Bookmark this page, or use the install icon in the address bar to get it as an app.';
const page=h=>{document.body.classList.add('setup');$h('#view').innerHTML=`<div class="w"><section class="sec s hostp">${h}</section></div>`};
const restore=async file=>{let d;try{d=JSON.parse(await file.text())}catch{}if(!d||!obj(d.docs))throw Error('That is not a Co-op HQ backup file.');let n=0;for(const p in d.docs)if(/^[a-z]+\/[\w.-]+$/.test(p)&&obj(d.docs[p])){write(p,d.docs[p]);n++}return n};
const backup=()=>downloads.save({filename:`coop-hq-backup-${new Date().toLocaleDateString('en-CA')}.json`,data:J({made:new Date().toISOString(),docs:load().docs})});
const setLink=l=>{link=l;LS.setItem('hqlink',J(l));LS.removeItem('hqlocal')};
let sqlText=null;const newKey=()=>{let k=LS.getItem('hqnewkey');if(!k){k=rnd(32);LS.setItem('hqnewkey',k)}return k};
async function sqlFor(k){sqlText??=await(await fetch('setup.sql')).text();return sqlText.replace('__HASH__',await sha(k))}

function gate(){return new Promise(done=>{
 const h=location.hash.startsWith('#k=')?parse(location.hash):null;
 const open=()=>{document.body.classList.remove('setup');if(location.hash.startsWith('#k='))history.replaceState(null,'',app&&ios?location.href:'#today');done()};
 if(h&&shared)SS.clear();if(h){const same=link&&J(h)===J(link);if(!same){if(link)Object.assign(mem,{v:0});setLink(h);load();mem.v=0;save()}
  if(same||app)return open();
  page(`<h1>This device is linked</h1><p>Your tracker, streak and code are loading here now. There is no password to type again.</p><p><strong>Put it on your home screen.</strong> ${homeTip}</p><div class="r"><button id="hgo">Open Co-op HQ</button></div>`);$h('#hgo').onclick=open;return}
 if(link||LS.getItem('hqlocal'))return open();
 welcome(open)})}
function welcome(open){const msg=SS.hqmsg||'';SS.removeItem('hqmsg');page(`<h1>Sign in</h1>${msg?`<p>${E(msg)}</p>`:''}
 <form id="hform" class="s"><input type="text" name="username" autocomplete="username" value="coop-hq" hidden><label>Password<input id="hpw" type="password" autocomplete="current-password" autofocus></label>
 <label class="hck"><input type="checkbox" id="hkeep"> <span>Keep me signed in. Only tick this on your own device.</span></label><div class="r"><button id="hin">Sign in</button></div></form><p id="herr" role="alert"></p>
 <details><summary>Other ways in</summary><label>Paste your private link<input id="hlink" autocomplete="off" placeholder="https://…#k=…"></label><div class="r"><button class="g" id="huse">Link this device</button><button class="g" id="hloc">Try it without an account</button><button class="t" id="hset">Use a different Supabase project</button></div></details>`);
 const er=t=>$h('#herr').textContent=t;$h('#hpw').focus();
 $h('#hform').onsubmit=async e=>{e.preventDefault();const pw=$h('#hpw').value,b=$h('#hin'),keep=$h('#hkeep').checked;if(!pw)return er('Type your password.');b.disabled=true;er('Signing in…');
  try{const r=await rpc(CFG,'hq_login',{p:await hash(pw),keep});if(r.k){const l=J({...CFG,k:r.k,s:1});if(keep)localStorage.setItem('hqlink',l);else{SS.hqshared='1';SS.hqseen=Date.now();SS.hqlink=l}history.replaceState(null,'','#today');return location.reload()}
   er(r.none?'No password has been set yet. On a device that already opens Co-op HQ, go to Kit, then Sign-in, and choose one.':r.wait?`Too many wrong tries. Try again in ${r.wait} minute${r.wait>1?'s':''}.`:'That password is not right.')}catch(x){er(x.message)}b.disabled=false;$h('#hpw').select()};
 $h('#hset').onclick=()=>setup(open);$h('#hloc').onclick=()=>{LS.setItem('hqlocal','1');open()};
 $h('#huse').onclick=async()=>{const l=parse($h('#hlink').value);if(!l)return er('That link is not complete. Copy all of it, including the part after #k=.');er('Checking…');try{await rpc(l,'hq_sync',{k:l.k,since:1e15,ops:[]});setLink(l);open()}catch(e){er(e.message)}}}
function setup(open,back){page(`<h1>Set up syncing</h1><p>About five minutes, once. Your data goes into a free Supabase project that you own.</p>
 <ol class="stp2"><li><strong>Open a project.</strong> Make a new free one, or use one you have. <a href="https://supabase.com/dashboard" target="_blank" rel="noopener">Open Supabase</a></li>
 <li><strong>Run the setup.</strong> Copy this, paste it into the SQL Editor there, and press Run. It is safe to run twice. <span class="r"><button class="g" id="hsql">Copy the setup SQL</button></span></li>
 <li><strong>Connect it.</strong> Both of these are under Project Settings, API Keys, or behind the Connect button.<label>Project URL<input id="hu" autocomplete="off" placeholder="https://abcdefgh.supabase.co"></label><label>Publishable key<input id="ha" autocomplete="off" placeholder="sb_publishable_…"></label></li></ol>
 <div class="r"><button id="hcon">Connect</button><button class="g" id="hback">Back</button></div><p class="m" id="herr" role="alert"></p>`);
 $h('#hsql').onclick=async e=>{const b=e.currentTarget;b.textContent=await clip(await sqlFor(newKey()))?'Copied':'Copying was blocked'};$h('#hback').onclick=()=>back?back():welcome(open);
 $h('#hcon').onclick=async()=>{const u=$h('#hu').value.trim().replace(/\/(rest\/v1\/?)?$/,''),a=$h('#ha').value.trim(),m=$h('#herr');if(!/^https?:\/\/[^\s/]+$/.test(u))return m.textContent='The project URL looks like https://abcdefgh.supabase.co';if(/^sb_secret_/.test(a)||a.startsWith('eyJ')&&/service_role/.test(atob(a.split('.')[1]||'')))return m.textContent='That is the secret key. Use the publishable one (or "anon").';if(!a)return m.textContent='Paste the publishable key too.';
  m.textContent='Connecting…';const l={u,a,k:newKey()};try{const r=await rpc(l,'hq_sync',{k:l.k,since:1e15,ops:[]});setLink(l);LS.removeItem('hqnewkey');load();for(const p in mem.docs)if(!(p in mem.base))mem.base[p]=null;mem.v=0;save();if(back)return location.reload();r.n||Object.keys(mem.docs).length?open():first(open)}catch(e){m.textContent=/no longer works/.test(e.message)?'Connected, but the SQL that ran there was from a different setup. Copy it again from step 2 and run it.':e.message}}}
function first(open){page(`<h1>Bring your data in</h1><p>Choose the backup file from Claude and your applications, notes, stories and people come with you. You can also do this later in Kit.</p><input type="file" id="hf" accept=".json,application/json" hidden><div class="r"><button id="hpick">Choose backup file</button><button class="g" id="hskip">Start empty</button></div><p class="m" id="herr" role="alert"></p>`);
 $h('#hpick').onclick=()=>$h('#hf').click();$h('#hskip').onclick=open;$h('#hf').onchange=async e=>{try{await restore(e.target.files[0]);open()}catch(x){$h('#herr').textContent=x.message}}}

window.HOST={box:LS,ready:async()=>{await gate();load();if(link&&!mem.v){$h('#view').innerHTML='<div class="w" style="padding-block:40px"><p>Bringing your data in…</p></div>';await sync();if(!mem.v){page(`<h1>Could not sync yet</h1><p>${E(st.err)}</p><div class="r"><button onclick="location.reload()">Try again</button></div>`);return new Promise(()=>{})}}
  else if(link)await Promise.race([sync(),new Promise(r=>setTimeout(r,1500))]);live=true;getFeed();aiCheck();status()},status,ai:()=>ai,
 kit:()=>`<section class="sec s"><h2>Claude</h2><p class="m">${ai?.on?`Answers show up right here, using your own API key. $${ai.usd.toFixed(2)} of $${ai.cap} used this month. At the limit it stops, so it cannot cost more.`:`${ai?.why?E(ai.why)+' ':''}The Claude buttons copy a ready prompt and open Claude, so everything still works.`}</p>${link?'<div class="r"><button class="g" data-act="haicheck">Check the API key again</button></div>':''}</section><section class="sec s" id="signin"><h2>Sign-in</h2>${link?`${shared?'<p class="m">You are on a shared computer. Nothing stays here after you sign out or close this tab.</p>':`<p class="m">${link.s?'You stay signed in here until you press Sign out.':'This device is linked, so it opens without signing in.'} <span id="pwmsg"></span></p><form id="pwform" class="f4" onsubmit="return false"><input type="text" name="username" autocomplete="username" value="coop-hq" hidden><label>New password<input id="hq-pw" type="password" autocomplete="new-password" placeholder="At least 10 characters"></label><label>Type it again<input id="hq-pw2" type="password" autocomplete="new-password"></label></form>`}<div class="r">${shared?'':'<button data-act="hpass">Save password</button>'}<button class="${shared?'':'g'}" data-act="hout">Sign out</button></div>`:`<p class="m">Everything is saved on this device only. Sign in to use it everywhere.</p><div class="r"><button data-act="hsignin">Sign in</button></div>`}<p class="m" id="syncmsg">${E(st.err)}</p></section>${shared?'':`<section class="sec s" id="devices"><h2>Your devices</h2>${link&&!link.s?`<p class="m">On a phone or computer you own, scan this instead of typing the password. Anyone who has it can open your tracker.</p><details><summary>Show the code</summary><div class="qr">${qr(url())}</div></details><div class="r"><button class="g" data-act="hlink">Copy my link</button><button class="g" data-act="hrekey">Make a new link</button></div>`:'<p class="m">On another device, open this site and sign in.</p>'}<div class="r"><button class="g" data-act="hbackup">Download a backup</button><button class="g" data-act="hrestore">Restore from a backup</button><input type="file" id="hf2" accept=".json,application/json" hidden></div></section>`}`,
 acts:{haicheck:async()=>{LS.removeItem('hqaioff');await aiCheck();window.toast(ai?.on?'It works. Answers show up right here.':ai?.why||'It did not answer. Try again later.');dispatchEvent(new Event('hqai'))},hlink:async()=>window.toast(await clip(url())?'Link copied. Send it only to yourself.':'Copying was blocked by the browser'),hbackup:()=>{backup()},hout:()=>signOut(st.out),hsignin:()=>{LS.removeItem('hqlocal');location.reload()},
  hpass:async()=>{const a=$h('#hq-pw').value,b=$h('#hq-pw2').value;if(a.length<10)return window.toast('Use at least 10 characters. A few random words work well.');if(a!==b)return window.toast('The two passwords do not match');try{await rpc(link,'hq_password',{k:link.k,p:await hash(a)});st.pw=true;$h('#hq-pw').value=$h('#hq-pw2').value='';status();window.toast('Password saved. Other computers that used an old one are signed out.')}catch(e){window.toast(e.message)}},
  hrestore:()=>{const f=$h('#hf2');f.onchange=async()=>{try{const n=await restore(f.files[0]);window.toast(`Restored ${n} items`)}catch(e){window.toast(e.message)}};f.click()},
  hrekey:async()=>{const k=rnd(32);try{await rpc(link,'hq_rekey',{k:link.k,h:await sha(k)});setLink({...link,k});window.toast('New link made. Other devices need it to keep syncing.');dispatchEvent(new Event('hashchange'))}catch(e){window.toast(e.message)}}}};
if('serviceWorker'in navigator&&location.protocol!=='file:')addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));
if(!ios){const m=document.createElement('link');m.rel='manifest';m.href='manifest.webmanifest';document.head.append(m)}
})();
