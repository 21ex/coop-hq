"""Reads company job boards that offer a public API and keeps Canadian internships. Usage: boards.py boards.json out.json
Workday is left out on purpose: it asks automated runs to stop, so those companies come from the lists instead."""
import json,re,sys,time,datetime,urllib.request,urllib.parse,urllib.error
from concurrent.futures import ThreadPoolExecutor
UA='co-op-hq/1.0 (personal internship page; reads each board a few times a day)'
INTERN=re.compile(r'\b(interns?|internships?|co-?op|co op|stagiaire|stage|students?|summer analyst|placement|apprentice\w*)\b',re.I)
GRAD=re.compile(r"\b(ph\.?\s?d|master'?s|mba|m\.?eng|postdoc\w*)\b",re.I)
CA=re.compile(r'\b(canada|ontario|qu[eé]bec|british columbia|alberta|toronto|markham|mississauga|vaughan|oakville|waterloo|kitchener|ottawa|kanata|montr[eé]al|vancouver|calgary)\b|, (ON|BC|QC|AB|NS|MB|SK|NB)\b',re.I)
US=re.compile(r', (AL|AZ|AR|CA|CO|CT|DE|FL|GA|IL|IN|KY|LA|MA|MD|ME|MI|MN|MO|NC|NH|NJ|NV|NY|OH|OK|OR|PA|SC|TN|TX|UT|VA|VT|WA|WI)\b')
def get(u):
    for n in(0,1):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'application/json'}),timeout=20) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code<500 or n: raise
        except (OSError,ValueError):
            if n: raise
        time.sleep(2)
def greenhouse(s,_):
    for x in get(f'https://boards-api.greenhouse.io/v1/boards/{s}/jobs')['jobs']: yield x['title'],(x.get('location') or {}).get('name'),x['absolute_url'],x.get('first_published') or x.get('updated_at')
def ashby(s,_):
    for x in get(f'https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(s)}')['jobs']: yield x['title'],'; '.join([x.get('location') or '']+[(l.get('location') or '') for l in x.get('secondaryLocations') or []]).strip('; '),x.get('jobUrl') or x.get('applyUrl'),x.get('publishedAt')
def lever(s,_):
    for x in get(f'https://api.lever.co/v0/postings/{s}?mode=json'):
        c=x.get('categories') or {}; t=x.get('createdAt')
        yield x['text'],'; '.join(c.get('allLocations') or [c.get('location') or '']),x['hostedUrl'],datetime.datetime.fromtimestamp(t/1000,datetime.timezone.utc).isoformat() if t else ''
def smartrecruiters(s,_):
    at=0
    while at<2000:
        L=get(f'https://api.smartrecruiters.com/v1/companies/{s}/postings?limit=100&offset={at}')['content']
        for x in L:
            l=x.get('location') or {}; c={'ca':'Canada','us':'United States'}.get((l.get('country') or '').lower(),l.get('country'))
            yield x['name'],', '.join(v for v in(l.get('city'),l.get('region'),c) if v),f"https://jobs.smartrecruiters.com/{s}/{x['id']}",x.get('releasedDate')
        if len(L)<100: return
        at+=100; time.sleep(.3)
def oracle(s,q):
    host,site=s.split('/'); at=0
    while at<500:
        f=f'findReqs;siteNumber={site},limit=25,offset={at},sortBy=POSTING_DATES_DESC'+(f',keyword={urllib.parse.quote(q)}' if q else '')
        i=get(f'https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations&finder={f}')['items'][0]
        for x in i.get('requisitionList') or []: yield x['Title'],'; '.join([x.get('PrimaryLocation') or '']+[l.get('Name') or '' for l in x.get('secondaryLocations') or []]),f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{x['Id']}",x.get('PostedDate')
        at+=25
        if at>=int(i.get('TotalJobsCount') or 0): return
        time.sleep(1)
KIND=dict(greenhouse=greenhouse,ashby=ashby,lever=lever,smartrecruiters=smartrecruiters,oracle=oracle)
def system(ats):
    """One system at a time, spaced out, so no service sees a burst."""
    got=[]; bad=[]; n=0
    for b in [b for b in B if b['ats']==ats]:
        try:
            for t,l,u,d in KIND[ats](b['slug'],b.get('search','')):
                n+=1; t=(t or '').strip(); l=l or ''
                if not u or not INTERN.search(t) or GRAD.search(t): continue
                if l and not CA.search(US.sub('',l)+' '+t): continue
                got.append(dict(company=b['name'],title=t,location=l or 'Canada',url=u,posted=(d or '')[:10],term=''))
        except Exception as e: bad.append(f"{b['name']} ({type(e).__name__}{' '+str(e.code) if hasattr(e,'code') else ''})")
        time.sleep(.3)
    return ats,n,got,bad
if __name__=='__main__':
    B=json.load(open(sys.argv[1],encoding='utf-8')); jobs=[]; bad=[]
    with ThreadPoolExecutor(5) as P:
        for ats,n,g,b in P.map(system,KIND): jobs+=g; bad+=b; print(f'{ats}: {n} jobs read, {len(g)} Canadian internships, {len(b)} boards failed')
    if bad: print('Did not answer:',', '.join(bad))
    json.dump(dict(boards=len(B),failed=len(bad),jobs=jobs),open(sys.argv[2],'w'),ensure_ascii=False)
