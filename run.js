// Runs the learner's Python (Pyodide) or SQL (sql.js) off the main thread. The page stops this worker if code never ends.
const base=new URL('py/',self.location.href).href,real=self.fetch.bind(self),say=m=>self.postMessage({say:m});
// Python's standard library ships here as readable source in py/pystd.json. Pyodide expects one bundle at start-up, so it is put together in memory, uncompressed.
const CRC=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0}return b=>{let c=0xffffffff;for(let i=0;i<b.length;i++)c=t[(c^b[i])&255]^(c>>>8);return(c^0xffffffff)>>>0}})();
function bundle(files){const E=new TextEncoder,parts=[],dir=[];let at=0,n=0;for(const[k,v]of Object.entries(files)){const name=E.encode(k),b=E.encode(v),crc=CRC(b),h=new DataView(new ArrayBuffer(30)),c=new DataView(new ArrayBuffer(46));
 h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,0x800,true);h.setUint16(12,33,true);h.setUint32(14,crc,true);h.setUint32(18,b.length,true);h.setUint32(22,b.length,true);h.setUint16(26,name.length,true);
 c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint16(8,0x800,true);c.setUint16(14,33,true);c.setUint32(16,crc,true);c.setUint32(20,b.length,true);c.setUint32(24,b.length,true);c.setUint16(28,name.length,true);c.setUint32(42,at,true);
 parts.push(h.buffer,name,b);dir.push(c.buffer,name);at+=30+name.length+b.length;n++}
 const size=dir.reduce((a,x)=>a+x.byteLength,0),e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,n,true);e.setUint16(10,n,true);e.setUint32(12,size,true);e.setUint32(16,at,true);return new Blob([...parts,...dir,e.buffer])}
self.fetch=async(u,o)=>{const n=String(u.url||u);if(/python_stdlib/.test(n))return new Response(bundle(await(await real(base+'pystd.json')).json()));const r=await real(u,o);if(!/asm\.wasm/.test(n)||/sql/.test(n)||!r.body)return r;const rd=r.body.getReader(),parts=[];let got=0,was=-1;for(;;){const{done,value}=await rd.read();if(done)break;parts.push(value);got+=value.length;const q=Math.min(99,Math.round(got/10105545*100));if(q!==was)say(`Getting Python ready, ${was=q}%`)}return new Response(new Blob(parts),{status:200,headers:{'Content-Type':'application/wasm'}})};
let py,sq;
const HARNESS=`
import sys, io, json, copy, traceback
def __norm(x):
    if isinstance(x, tuple): return [__norm(i) for i in x]
    if isinstance(x, list): return [__norm(i) for i in x]
    if isinstance(x, set): return sorted((__norm(i) for i in x), key=repr)
    if isinstance(x, dict): return {str(k): __norm(v) for k, v in x.items()}
    return x
def __why(e):
    if isinstance(e, SyntaxError): return f"Line {e.lineno}: {type(e).__name__}: {e.msg}"
    line = None
    for f in traceback.extract_tb(e.__traceback__):
        if f.filename == "you.py": line = f.lineno
    return (f"Line {line}: " if line else "") + f"{type(e).__name__}: {e}"
def __run(src, fn, tests, order_free):
    out, res, ns, keep = io.StringIO(), [], {"__name__": "you"}, sys.stdout
    sys.stdout = out
    try:
        try:
            exec(compile(src, "you.py", "exec"), ns)
        except BaseException as e:
            return json.dumps({"error": __why(e), "out": out.getvalue()[:2000]})
        f = ns.get(fn)
        if not callable(f): return json.dumps({"error": f"There is no function called {fn}. Keep the name on the first line.", "out": out.getvalue()[:2000]})
        for t in json.loads(tests):
            r = {}
            try:
                got = __norm(f(*copy.deepcopy(t["a"]))); want = __norm(t["w"]); g, w = got, want
                if order_free and isinstance(got, list):
                    s = lambda a: sorted((sorted(i, key=repr) if isinstance(i, list) else i for i in a), key=repr)
                    g, w = s(got), s(want)
                r["ok"] = g == w and type(g) == type(w); r["got"] = repr(got)[:300]
            except BaseException as e:
                r["ok"] = False; r["err"] = __why(e)
            res.append(r)
        return json.dumps({"res": res, "out": out.getvalue()[:2000]})
    finally:
        sys.stdout = keep
`;
self.onmessage=async({data:d})=>{try{
 if(d.sql){if(!sq){say('Opening the database');importScripts(base+'sql-wasm.js');sq=await initSqlJs({locateFile:f=>base+f})}
  self.postMessage({id:d.id,go:1});const db=new sq.Database();db.run(d.schema);let r;try{r=db.exec(d.code)}catch(e){self.postMessage({id:d.id,error:String(e.message||e)});db.close();return}db.close();const t=r[r.length-1];self.postMessage({id:d.id,table:t?{cols:t.columns,rows:t.values}:{cols:[],rows:[]}});return}
 if(!py){say('Getting Python ready');importScripts(base+'pyodide.js');py=await loadPyodide({indexURL:base});py.runPython(HARNESS)}
 self.postMessage({id:d.id,go:1});if(d.code==null)return;const f=py.globals.get('__run'),s=f(d.code,d.fn,JSON.stringify(d.tests),!!d.any);f.destroy();self.postMessage({id:d.id,...JSON.parse(s)})
}catch(e){self.postMessage({id:d.id,fatal:String(e&&e.message||e).slice(0,300)})}};
