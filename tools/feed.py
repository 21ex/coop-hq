"""Co-op HQ feed. Usage: python3 -I feed.py <feeds_dir> <out.json>
Reads cloned GitHub internship trackers, keeps what fits, scores it, writes one JSON document."""
import sys,json,re,hashlib,datetime,html,os
D,OUT=sys.argv[1],sys.argv[2]
NOW=datetime.datetime.now(datetime.timezone.utc)
GTA=r'toronto|markham|mississauga|scarborough|vaughan|thornhill|concord|richmond hill|oshawa|whitby|ajax|pickering|bowmanville|clarington|durham|brampton|oakville|burlington|north york|etobicoke|newmarket|aurora|\bgta\b'
ONT=GTA+r'|, on\b|ontario|ottawa|kanata|waterloo|kitchener|hamilton|guelph|london, on'
REM=r'remote'
ROLE=r'software|developer|develop|full.?stack|front.?end|back.?end|web|mobile|ios\b|android|programm|\bqa\b|quality assurance|test|automation|data|analytic|\bbi\b|business intelligence|business system|systems? analyst|\bit\b|information tech|technology|technical|cyber|security|cloud|devops|platform|\bai\b|machine learning|\bml\b|digital|application|product|site reliability|infrastructure|support|agile|database|\bsql\b|\brpa\b|ux'
NOROLE=r'\bphd\b|doctoral|master.?s|\bmba\b|graduate student|electrical|mechanical|\bcivil\b|hardware|\basic\b|\brtl\b|\bfpga\b|silicon|analog|photonic|manufactur|chemical|structural|geotech|survey|embedded|firmware|\bgnc\b|robotic|research scientist|supply chain|marketing|human resources|\bhr\b|sales|accounting|\btax\b|actuar|drilling|mining|mine |pharma|clinical|physical design|verification engineer|design verification|circuit|signal|new grad|stagiaire|praticien|logiciel|physics|materials|energy eng|mechatronic'
def norm(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'\\([\\()!\[\]|])',r'\1',s or ''))).strip()
def clean(u):
    u=html.unescape(u or ''); u=re.sub(r'([?&])(utm_[a-z]+|ref|source|gh_src|src)=[^&]*',r'\1',u,flags=re.I)
    return re.sub(r'[?&]+$','',re.sub(r'([?&])&+',r'\1',u))
def date(s):
    s=norm(s)
    for f in('%b %d, %Y','%Y-%m-%d','%B %d, %Y'):
        try: return datetime.datetime.strptime(s,f).date().isoformat()
        except ValueError: pass
    m=re.match(r'(\d+)d$',s)
    return (NOW.date()-datetime.timedelta(days=int(m[1]))).isoformat() if m else ''
rows=[]; status={}
FIRST={}
try: FIRST={x['id']:(x['posted'],x.get('first') or x['posted']) for x in json.load(open(sys.argv[3],encoding='utf-8'))['items']}
except (IndexError,OSError,ValueError,KeyError): pass
def path(*a):
    return os.path.join(D,*a)
DL={}
def add(co,ro,loc,term,url,posted,src,deg=(),cat=''):
    m=re.match(r'Apply by ([A-Z][a-z]{2} \d{1,2})$',term or '')
    if m:
        d=datetime.datetime.strptime(m[1]+' '+str(NOW.year),'%b %d %Y').date(); DL[clean(url)]=(d if d>=NOW.date()-datetime.timedelta(days=60) else d.replace(year=d.year+1)).isoformat(); term=''
    if url.startswith('http'): rows.append(dict(co=norm(co),role=norm(ro),loc=norm(loc),term=term,url=clean(url),posted=posted,src=src,deg=list(deg),cat=cat))
p=path('simplify','.github','scripts','listings.json')
if os.path.exists(p):
    L=json.load(open(p,encoding='utf-8')); status['Simplify']=len(L)
    for x in L:
        if not x.get('active') or not x.get('is_visible',True): continue
        add(x['company_name'],x['title'],'; '.join(x['locations']),', '.join(x.get('terms',[])),x['url'],datetime.datetime.fromtimestamp(x['date_posted'],datetime.timezone.utc).date().isoformat(),'Simplify',x.get('degrees',[]),x.get('category',''))
def table(name,label,lo,da,tcol=None):
    p=path(name,'README.md')
    if not os.path.exists(p): return
    n=0; prev=''
    for ln in open(p,encoding='utf-8'):
        if not ln.startswith('|') or 'http' not in ln or '🚧' in ln or '🔒' in ln or 'Closed' in ln: 
            continue
        c=[t.strip() for t in re.split(r'(?<!\\)\|',ln.strip().strip('|'))]
        if len(c)<5: continue
        co=re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',c[0]).replace('*','')
        co=prev if '↳' in co else co; prev=co
        cells=c[1:]
        links=[u for t in cells for u in re.findall(r'\]\((https?://[^\s()]+)\)',t) if 'shields.io' not in u]
        if not links: continue
        term=c[tcol] if tcol else ''
        add(co,re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',c[1]),c[lo],term,links[-1],date(c[da]),label); n+=1
    status[label]=n
table('negarprh','negarprh',2,4)
table('whoshiring','whoshiringtech',2,3)
table('bobwill','Canadian list',2,4)
import csv
p=path('iship','alerts.csv')
if os.path.exists(p):
    n=0
    for x in csv.DictReader(open(p,encoding='utf-8')):
        u=x['link']; m=re.search(r'/job/([^/]+)/',u); loc=x['location']
        if re.match(r'\d+ Locations?|$',loc or ''): loc=m[1].replace('-',' ') if m else loc
        loc=re.sub(r'(?i)^(\w[\w ]*?) (ontario|on)( can(ada)?)?$',lambda k:k[1].title()+', ON',loc)
        if not re.search(r'(?i)canada|, on$|ontario|toronto|markham|mississauga|vaughan|scarborough|oakville|oshawa|pickering|whitby',loc): continue
        add(x['company'],x['role_title'],loc,'Summer 2027' if re.search(r'(?i)summer|may',x['role_title']) else '',u,x['posted_at'][:10],'iship-scan'); n+=1
    status['iship-scan']=n
WIDE={'Simplify','intern-radar'}  # lists that also carry US postings
def feedjson(name,label,file,co,ro,term,url,posted,loc='location',keep=lambda x:True):
    p=path(name,*[f for f in file.split('/') if f])
    if not os.path.exists(p): return
    try:
        d=json.load(open(p,encoding='utf-8')); d=d if isinstance(d,list) else d.get('jobs') or d.get('roles') or []; n=0
        for x in d:
            if not keep(x): continue
            l=x.get(loc) or ''; l='; '.join(map(str,l)) if isinstance(l,list) else l
            t=x.get(term) or '' if term else ''; t=', '.join(map(str,t)) if isinstance(t,list) else str(t)
            add(x.get(co) or '',x.get(ro) or '',l,t,x.get(url) or '',str(x.get(posted) or '')[:10],label); n+=1
        status[label]=n
    except (ValueError,TypeError,AttributeError,KeyError) as e: print('skipped',label,type(e).__name__)
open_=lambda x:(x.get('status') or 'open')=='open'
feedjson('radar','intern-radar','state/feed.json','company','title','term','url','posted_at')
feedjson('coawp','coawp','listings.json','company','title','terms','apply_url','posted','locations')
feedjson('tony','canada-coop','data/roles.json','company','title','term','url','posted',keep=lambda x:x.get('type')=='Co-op/Intern')
feedjson('fx','fxtiion','listings.json','company','role','term','url','date_posted',keep=open_)
feedjson('frogg','frogg','listings.json','company','role','term','link','date_posted',keep=open_)
for n_ in('biz','fin','eng'): feedjson('coawp'+n_,'coawp '+n_,'listings.json','company','title','terms','apply_url','posted','locations')
feedjson('krishi','toronto ai radar','feed.json','company','title','term','url','date')
def flat(name,label,file,f):
    p=path(name,*file.split('/'))
    if not os.path.exists(p): return
    n=0
    for x in f(p):
        if x: add(*x,label); n+=1
    status[label]=n
def atlas(p):
    for x in json.load(open(p,encoding='utf-8'))['internships']:
        if (x.get('status') or 'open').lower() not in('open','unknown'): continue
        L=x.get('locations') or []; l='; '.join(', '.join(str(v) for v in(g.get('city'),g.get('region') or g.get('state'),g.get('country')) if v) if isinstance(g,dict) else str(g) for g in L)
        if not re.search(r'(?i)canad|, on\b|ontario|\bCA$',l) or re.search(r'(?i)california',l): continue
        yield x['company']['name'],x['role'],l,f"{(x.get('season') or '').title()} {x.get('year') or ''}".strip(),x['apply_url'],str(x.get('posted_at') or x.get('date_posted') or x.get('posted') or '')[:10]
def franck(p):
    for ln in open(p,encoding='utf-8'):
        if not ln.startswith('|') or 'Apply' not in ln: continue
        c=[t.strip() for t in ln.strip().strip('|').split('|')]; u=re.search(r'href="([^"]+)"',ln)
        if len(c)<6 or not u: continue
        yield c[0],re.sub(r'^NEW ','',c[1]),c[2],c[3].split(' - ')[0],u[1],date(re.sub(r'<.*','',c[4]))
def zapply(p):
    for ln in open(p,encoding='utf-8'):
        c=[t.strip() for t in ln.strip().strip('|').split('|')]; u=re.findall(r'\]\((https?://[^\s()]+)\)',ln)
        if not ln.startswith('| **') or len(c)<6 or not u: continue
        g=re.search(r'(\d+)(h|d|w|mo)',c[3]); d=int(g[1])*{'h':0,'d':1,'w':7,'mo':30}[g[2]] if g else None
        yield c[0].strip('*'),c[1],c[2]+', Canada','',u[-1],(NOW.date()-datetime.timedelta(days=d)).isoformat() if d is not None else ''
def kevin(p):
    for x in json.load(open(p,encoding='utf-8'))['listings']:
        if 'Canada' in(x.get('countries') or []): yield x['company'],x['title'],'; '.join(x['locations']),'',x.get('applyUrl') or x['url'],x['postedAt'][:10]
flat('atlas','internatlas','generated/exports/internships.json',atlas); flat('franck','canada auto','INTERNSHIPS.md',franck); flat('zapply','zapply','README.md',zapply); flat('kevin','kevin 2027','.github/scripts/listings.json',kevin)
feedjson('boards.json','company boards','','company','title','term','url','posted')
p=path('ottawa','README.md')
if os.path.exists(p):
    n=0
    for ln in open(p,encoding='utf-8'):
        m=re.match(r'\| \[(.+?)\]\((https?://[^\s]+)\) \| (.+?) \| .+? \| (.+?) \| (.+?) \| (.+?) \|',ln)
        if not m: continue
        w=m[6].lower().strip(); g=re.match(r'(\d+) (day|week|month)',w); off=0 if re.search('today|hour|minute|just',w) else 1 if 'yesterday' in w else int(g[1])*{'day':1,'week':7,'month':30}[g[2]] if g else None
        add(m[3],m[1],m[4],m[5].replace('-','') if m[5].strip()=='-' else m[5],m[2],(NOW.date()-datetime.timedelta(days=off)).isoformat() if off is not None else date(m[6]),'toronto/ottawa radar'); n+=1
    status['toronto/ottawa radar']=n
CORE=r"software|develop|programm|\bswe\b|\bsde\b|back.?end|front.?end|full.?stack|\bweb\b|mobile|devops|cloud|machine learning|\bml\b|\bai\b|data (scien|engineer|analyst|analytics|specialist|quality|manage)|business intelligence|\bbi\b|cyber|information security|\bqa\b|quality (assurance|engineer)|test (auto|engineer|analyst)|automation|database|\bsql\b|systems? analyst|business systems|information tech|\bit\b|application (support|develop)|network|infrastructure|technology|technical (consult|analyst|business|product|program)|\bux\b|site reliability"
BIZ=r"administrat|coordinator|communicat|marketing|sales|pricing|trade (desk|support)|treasury|tax|audit|accounting|underwrit|claims|human resource|talent|recruit|legal|environmental|transport|construction|procurement|supply chain|operational|operations|process (engineer|and)|credit|lending|wealth|advis|client|customer|strateg|product control|risk|compliance|crimes|design|brand|content|events?|field|scientific|laborator|safety|facilit|material|mechanic|civil|chemical|nursing|clinical|research"
def key(u):
    m=re.search(r'(R[-_]?\d{5,}|JR\d+|jobId=\d+|jobs/\d+|/\d{6,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{20,})',u,re.I)
    host=re.sub(r'^https?://(www\.)?','',u).split('/')[0]
    return (host+m[1].lower()) if m else u.lower().split('?')[0]
seen={}
for r in rows:
    US=r',\s*(a[klrz]|c[aot]|d[ce]|fl|ga|hi|i[adln]|k[sy]|la|m[adeinost]|n[cdehjmvy]|o[hkr]|pa|ri|s[cd]|t[nx]|ut|v[at]|w[aivy])$'
    segs=[g.strip() for g in r['loc'].split(';')]; segs=[g for g in segs if not re.search(US,g.lower())]
    t=r['role'].lower(); l='; '.join(segs).lower(); r['loc']='; '.join(sorted(segs,key=lambda g:not re.search(GTA,g.lower()))); tm=(r['term']+' '+r['role']).lower()
    if re.search(NOROLE,t) or not re.search(ROLE,t): continue
    if not re.search(r'intern|co-?op|student|summer|apprentice|work term|placement',t+' '+(' intern' if r['src'] in('Simplify','negarprh','Canadian list','coawp','canada-coop','fxtiion','frogg') else '')): continue
    canada=re.search(r'canada|, on\b|ontario|, bc\b|, qc\b|, ab\b',l) or r['src'] not in WIDE
    nyc=re.search(r'\bnyc\b|new york',l)
    gta=re.search(GTA,l); ont=re.search(ONT,l) and canada
    remote=re.search(REM,l) and canada and not re.search(r'remote in usa$',l)
    if r['src'] in WIDE and not canada: continue
    if not(gta or ont or remote or l.strip()=='canada'): continue
    if r['deg'] and not any(d.startswith('Bachelor') or d.startswith('Associate') for d in r['deg']): continue
    yrs=set(re.findall(r'20\d\d',tm))
    if yrs and '2027' not in yrs: continue
    if re.search(r'winter 2027|january|jan\.? 2027|fall 2027|september 2027|fall/winter|\bjan\b',tm) and not re.search(r'summer|spring|may',tm): continue
    undated=not r['posted']
    if undated: r['posted']=(FIRST.get(hashlib.sha1(key(r['url']).encode()).hexdigest()[:10]) or [NOW.date().isoformat()])[0]
    age=(NOW.date()-datetime.date.fromisoformat(r['posted'])).days
    if age>120: continue
    # score 0-100: location, track fit, term, freshness
    s=0; why=[]
    if gta: s+=25; why.append('GTA')
    elif remote: s+=22; why.append('remote')
    elif ont: s+=12; why.append('Ontario but not GTA')
    else: s+=8; why.append('no city listed')
    if re.search(r'\bqa\b|quality assurance|quality engineer|test|sdet',t): tr,res,f='QA / test','',35; why.append('QA role')
    elif re.search(r'\bdata\b|analytic|\bbi\b|business intelligence|\bsql\b|database|gis',t) and not re.search(r'data scien|machine learning|\bml\b|data cent',t): tr,res,f='Data / BI','',31; why.append('data role')
    elif re.search(r'cyber|security|privacy|\biam\b',t): tr,res,f='Security','',27; why.append('security role')
    elif re.search(r'full.?stack|front.?end|web|back.?end|mobile',t): tr,res,f='Web / full stack','',31; why.append('web role')
    elif re.search(r'business system|systems? analyst|business analyst|agile|product|\bit\b|information tech|technology|digital|support|technical|application',t): tr,res,f='IT / BSA / product','',29; why.append('IT or analyst role')
    elif re.search(r'data scien|machine learning|\bml\b|\bai\b|research',t): tr,res,f='AI / ML','',15; why.append('ML-heavy so a stretch')
    else: tr,res,f='Software','',26; why.append('developer role')
    s+=f
    if re.search(r'summer 2027|may 2027|spring 2027|summer',tm): s+=15
    elif 'n/a' in tm or not yrs: s+=5; why.append('confirm the term')
    if undated: s+=5; why.append('posting date not listed')
    elif age<=3: s+=18
    elif age<=7: s+=14
    elif age<=14: s+=10
    elif age<=30: s+=5
    else: why.append(f'{age} days old so check it is open')
    c=r['co'].lower()
    if re.search(r'\brbc\b|royal bank|\btd\b|bmo|cibc|scotiabank|national bank|manulife|sun ?life|intact|foresters|canada life|definity|aviva|desjardins|interac|moneris|tmx|\bopg\b|ontario power|bruce power|hydro one|ieso|metrolinx|rogers|telus|\bbell\b|loblaw|canadian tire|kpmg|deloitte|\bpwc\b|\bey\b|rsm|bdo|ibm|geotab|government|ontario|city of|aecon|candu|atkins|kinectrics|ge vernova',c): s+=10; why.append('hires many first-term co-ops')
    if re.search(r'jane street|citadel|hudson river|two sigma|optiver|imc |nvidia|google|meta\b|apple|openai|anthropic|databricks|stripe|figma|palantir|tower research|cerebras|tenstorrent|d\. ?e\. ?shaw|jump trading|akuna|drw|sig\b|susquehanna|waymo|roblox|ramp\b|cohere',c): s-=22; why.append('very selective')
    if re.search(r'operations associate|business support|client advisor|production|operations intern',t): s-=20; why.append('operations work, little tech')
    if re.search(r'senior|lead|graduate|4th year|final year|penultimate',t): s-=12
    if not re.search(CORE,t) and re.search(BIZ,t): s-=35; why.append('mostly a business role')
    LEN=r'(?<!\d)(\d{1,2})(?:\s*(?:-|–|to|or|/)\s*(\d{1,2}))?[\s-]*(?:months?|mos?)\b'
    m=re.search(LEN,t) or re.search(LEN,r['url'].lower().replace('_',' '))
    ln=('–'.join(x for x in m.groups() if x)+' months') if m and 1<=int(m[1])<=24 and int(m[2] or 1)<=24 else ''
    k=key(r['url']); i=hashlib.sha1(k.encode()).hexdigest()[:10]
    r2=dict(id=i,co=r['co'],role=r['role'],loc=r['loc'][:80],term=r['term'] if r['term']!='N/A' else '',posted=r['posted'],url=r['url'],src=r['src'],score=max(0,min(100,s)),track=tr,resume=res,why=', '.join(why),len=ln,first=FIRST.get(i,(0,NOW.isoformat(timespec='seconds')))[1])
    if undated: r2['undated']=1
    if clean(r['url']) in DL: r2['deadline']=DL[clean(r['url'])]
    if k not in seen or (seen[k]['src']=='iship-scan' and r['src']!='iship-scan'): seen[k]=r2
def co_(c):
    c=re.sub(r'\(.*?\)','',c.lower())
    for a,b in((r'royal bank of canada','rbc'),(r'bank of montreal','bmo'),(r'scotia ?bank|bank of nova scotia','scotia'),(r'pricewaterhousecoopers','pwc'),(r'ontario power generation','opg'),(r'toronto.dominion|td bank','td'),(r'advanced micro devices','amd')): c=re.sub(a,b,c)
    return re.sub(r'\W','',re.sub(r'\b(inc|canada|financial|group|corp|corporation|ltd|limited|the|llp|co|company)\b\.?','',c))
STOP=set('intern interns internship internships co op coop student students summer winter spring fall months month mos 2026 2027 4 8 12 16 and of the for in a an at to team program programs opportunity opportunities term toronto ontario on canada remote hybrid start may jan sept'.split())
def toks(t): return frozenset(w for w in re.split(r'[^a-z0-9+#]+',re.sub(r'quality assurance','qa',re.sub(r'\bdeveloper\b|\bdevelopment\b|\bengineering\b','engineer',t.lower()))) if w and w not in STOP and not w.isdigit())
def req(u):
    m=re.search(r'(?<![A-Za-z])(?:JR|R|REQ)[-_]?0*(\d{4,})',u); return m[1] if m else ''
THIRD=re.compile(r'linkedin\.com|trueinterview|go\.vansh|indeed\.|simplify\.jobs|jobright|coawp\.com')
ORDER=['Simplify','negarprh','whoshiringtech','Canadian list','company boards','iship-scan','intern-radar','coawp','canada-coop','fxtiion','frogg','toronto/ottawa radar']
rank_=lambda r:(ORDER.index(r['src']) if r['src'] in ORDER else 50,THIRD.search(r['url']) is not None,-r['score'])
uniq=[]; at={}
for r in sorted(seen.values(),key=rank_):
    c=co_(r['co']); a=toks(r['role']); q0=req(r['url']); hit=None
    for q in at.get(c,[]):
        b=q['_t']
        if q0 and q['_r']: 
            if q0==q['_r']: hit=q; break
            if not(a==b and r['src']!=q['src'] and THIRD.search(r['url'])): continue
        if a==b or (r['src']!=q['src'] and a and b and len(a&b)/min(len(a),len(b))>=.8 and len(a&b)>=min(2,len(a),len(b))): hit=q; break
    if hit:
        if THIRD.search(hit['url']) and not THIRD.search(r['url']): hit['url']=r['url']; hit['_r']=hit['_r'] or q0
        for k in('deadline','len','term'):
            if r.get(k) and not hit.get(k): hit[k]=r[k]
        continue
    r['_t']=a; r['_c']=c; r['_r']=q0; at.setdefault(c,[]).append(r); uniq.append(r)
for r in uniq: r.pop('_t'); r.pop('_c'); r.pop('_r')
by={}
for r in uniq:
    k=(re.sub(r'\W','',r['co'].lower()).replace('royalbankofcanada','rbc').replace('tdbank','td'),re.sub(r'\W','',re.sub(r'\(.*?\)|20\d\d|summer|intern(ship)?|co-?op|student|months?|\d','',r['role'].lower())))
    if k not in by or r['score']>by[k]['score']: by[k]=r
items=sorted(by.values(),key=lambda r:(-r['score'],r['posted']))
items=[r for r in items if r['score']>=25][:420]
json.dump(dict(updated=NOW.isoformat(timespec='seconds'),sources=status,count=len(items),items=items),open(OUT,'w'),ensure_ascii=False)
print(len(rows),'rows,',len(items),'kept',status)
