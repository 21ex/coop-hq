// Keeps the site working offline. Code is fetched fresh when online; the big Python files are kept after the first download.
const C='hq-2',SHELL=['./','index.html','rate.js','host.js','qr.js','data.js','study.js','run.js','setup.sql','icon.svg','lib/codemirror.css','lib/codemirror.js','lib/python.js','lib/sql.js','lib/closebrackets.js','lib/matchbrackets.js'];
addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(SHELL)).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>clients.claim())));
const keep=(q,r)=>{if(r.ok||r.type==='opaque'){const k=r.clone();caches.open(C).then(c=>c.put(q,k)).catch(()=>{})}return r};
addEventListener('fetch',e=>{const q=e.request,u=new URL(q.url);if(q.method!=='GET')return;const own=u.origin===location.origin,font=/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);if(!own&&!font)return;
 if(font||/\/py\//.test(u.pathname))return e.respondWith(caches.match(q).then(h=>h||fetch(q).then(r=>keep(q,r))));
 e.respondWith((async()=>{const hit=()=>caches.match(q,{ignoreSearch:true}).then(h=>h||(q.mode==='navigate'?caches.match('./'):undefined));const net=fetch(q).then(r=>keep(q,r));net.catch(()=>{});
  try{return await Promise.race([net,new Promise((_,no)=>setTimeout(()=>no(1),3000))])}catch{return await hit()||net}})())});
