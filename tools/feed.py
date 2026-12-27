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
def path(*a):
    return os.path.join(D,*a)
def add(co,ro,loc,term,url,posted,src,deg=(),cat=''):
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
    p=path(name,*file.split('/'))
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
p=path('ottawa','README.md')
if os.path.exists(p):
    n=0
    for ln in open(p,encoding='utf-8'):
        m=re.match(r'\| \[(.+?)\]\((https?://[^\s]+)\) \| (.+?) \| .+? \| (.+?) \| (.+?) \| (.+?) \|',ln)
        if not m: continue
        w=m[6].lower().strip(); g=re.match(r'(\d+) (day|week|month)',w); off=0 if re.search('today|hour|minute|just',w) else 1 if 'yesterday' in w else int(g[1])*{'day':1,'week':7,'month':30}[g[2]] if g else None
        add(m[3],m[1],m[4],m[5].replace('-','') if m[5].strip()=='-' else m[5],m[2],(NOW.date()-datetime.timedelta(days=off)).isoformat() if off is not None else date(m[6]),'toronto/ottawa radar'); n+=1
    status['toronto/ottawa radar']=n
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
    if not r['posted']: continue
    age=(NOW.date()-datetime.date.fromisoformat(r['posted'])).days
    if age>120: continue
    # score 0-100: location, track fit, term, freshness
    s=0; why=[]
    if gta: s+=25; why.append('GTA')
    elif remote: s+=22; why.append('remote')
    elif ont: s+=12; why.append('Ontario, not GTA')
    else: s+=8; why.append('Canada, city not listed')
    if re.search(r'\bqa\b|quality assurance|quality engineer|test|sdet',t): tr,res,f='QA / test','',35; why.append('QA role')
    elif re.search(r'\bdata\b|analytic|\bbi\b|business intelligence|\bsql\b|database|gis',t) and not re.search(r'data scien|machine learning|\bml\b|data cent',t): tr,res,f='Data / BI','',31; why.append('data role')
    elif re.search(r'cyber|security|privacy|\biam\b',t): tr,res,f='Security','',27; why.append('security role')
    elif re.search(r'full.?stack|front.?end|web|back.?end|mobile',t): tr,res,f='Web / full stack','',31; why.append('web role')
    elif re.search(r'business system|systems? analyst|business analyst|agile|product|\bit\b|information tech|technology|digital|support|technical|application',t): tr,res,f='IT / BSA / product','',29; why.append('IT or analyst role')
    elif re.search(r'data scien|machine learning|\bml\b|\bai\b|research',t): tr,res,f='AI / ML','',15; why.append('ML-heavy, stretch')
    else: tr,res,f='Software','',26; why.append('developer role')
    s+=f
    if re.search(r'summer 2027|may 2027|spring 2027|summer',tm): s+=15
    elif 'n/a' in tm or not yrs: s+=5; why.append('confirm the term')
    if age<=3: s+=18
    elif age<=7: s+=14
    elif age<=14: s+=10
    elif age<=30: s+=5
    else: why.append(f'{age} days old, check it is open')
    c=r['co'].lower()
    if re.search(r'\brbc\b|royal bank|\btd\b|bmo|cibc|scotiabank|national bank|manulife|sun ?life|intact|foresters|canada life|definity|aviva|desjardins|interac|moneris|tmx|\bopg\b|ontario power|bruce power|hydro one|ieso|metrolinx|rogers|telus|\bbell\b|loblaw|canadian tire|kpmg|deloitte|\bpwc\b|\bey\b|rsm|bdo|ibm|geotab|government|ontario|city of|aecon|candu|atkins|kinectrics|ge vernova',c): s+=10; why.append('hires many first-term co-ops')
    if re.search(r'jane street|citadel|hudson river|two sigma|optiver|imc |nvidia|google|meta\b|apple|openai|anthropic|databricks|stripe|figma|palantir|tower research|cerebras|tenstorrent|d\. ?e\. ?shaw|jump trading|akuna|drw|sig\b|susquehanna|waymo|roblox|ramp\b|cohere',c): s-=22; why.append('very selective')
    if re.search(r'operations associate|business support|client advisor|production|operations intern',t): s-=20; why.append('operations work, little tech')
    if re.search(r'senior|lead|graduate|4th year|final year|penultimate',t): s-=12
    m=re.search(r'(\d{1,2})[\s-]*(?:to|-)?[\s-]*(\d{0,2})[\s-]*months?',t)
    k=key(r['url']); i=hashlib.sha1(k.encode()).hexdigest()[:10]
    r2=dict(id=i,co=r['co'],role=r['role'],loc=r['loc'][:80],term=r['term'] if r['term']!='N/A' else '',posted=r['posted'],url=r['url'],src=r['src'],score=max(0,min(100,s)),track=tr,resume=res,why=', '.join(why))
    if k not in seen or (seen[k]['src']=='iship-scan' and r['src']!='iship-scan'): seen[k]=r2
def co_(c): return re.sub(r'\W','',re.sub(r'royal bank of canada','rbc',re.sub(r'bank of montreal','bmo',re.sub(r'scotia ?bank|bank of nova scotia','scotia',re.sub(r'\b(inc|canada|financial|group|corp|ltd|limited|the)\b','',c.lower())))))
STOP=set('intern internship co op coop student summer winter spring months month 2027 4 8 12 16 and of the for in a team - program'.split())
def toks(t): return set(w for w in re.split(r'\W+',t.lower()) if w and w not in STOP and not w.isdigit())
uniq=[]
for r in sorted(seen.values(),key=lambda r:(r['src']!='Simplify',-r['score'])):
    a=toks(r['role']); dup=False
    for q in uniq:
        if q['_c']!=co_(r['co']): continue
        b=q['_t']
        if a==b or (r['src']!=q['src'] and a and b and len(a&b)/min(len(a),len(b))>=.8): dup=True; break
    if not dup: r['_c']=co_(r['co']); r['_t']=a; uniq.append(r)
for r in uniq: r.pop('_t'); r.pop('_c')
by={}
for r in uniq:
    k=(re.sub(r'\W','',r['co'].lower()).replace('royalbankofcanada','rbc').replace('tdbank','td'),re.sub(r'\W','',re.sub(r'\(.*?\)|20\d\d|summer|intern(ship)?|co-?op|student|months?|\d','',r['role'].lower())))
    if k not in by or r['score']>by[k]['score']: by[k]=r
items=sorted(by.values(),key=lambda r:(-r['score'],r['posted']))
items=items[:280]
json.dump(dict(updated=NOW.isoformat(timespec='seconds'),sources=status,count=len(items),items=items),open(OUT,'w'),ensure_ascii=False)
print(len(rows),'rows,',len(items),'kept',status)
