"""Writes brief.txt: the postings list boiled down to what an assistant needs. Public data only. Usage: brief.py feed.json brief.txt"""
import json,sys,datetime
src,dst=(sys.argv[1:]+['feed.json','brief.txt'][len(sys.argv)-1:])[:2]
d=json.load(open(src,encoding='utf-8')); L=d['items']; now=datetime.datetime.now(datetime.timezone.utc); T=now.date()
at=lambda s:datetime.datetime.fromisoformat(s if 'T' in s else s+'T00:00:00+00:00')
def line(x): return '|'.join(str(v).replace('|','/') for v in(x['id'],x['score'],x['co'][:28],x['role'][:80],x['loc'].split(';')[0][:26],x.get('len') or '-',x.get('deadline') or '-','?' if x.get('undated') else x['posted']))
by=sorted(L,key=lambda x:-x['score'])
new=[x for x in by if (now-at(x['first'])).total_seconds()<26*3600 and x['score']>=60]
soon=sorted([x for x in L if x.get('deadline') and 0<=(datetime.date.fromisoformat(x['deadline'])-T).days<=14],key=lambda x:x['deadline'])
seen=set(); top=[]; per={}
for x in by:
    if per.get(x['co'],0)<3 and len(top)<30: top.append(x); per[x['co']]=per.get(x['co'],0)+1
out=[f"Co-op HQ postings. Refreshed {d['updated']} (UTC). {len(L)} listed, {sum(x['score']>=60 for x in L)} score 60+.",'Columns: id|fit|company|role|place|length|deadline|posted. Links and the full list: feed.json, match on id.']
for t,S in((f'NEW in the last day, 60+ ({len(new)}, first 20)',new[:20]),(f'DEADLINE within 14 days ({len(soon)})',soon[:20]),('TOP 30, three per company',top)): out+=['',t]+[line(x) for x in S]
open(dst,'w',encoding='utf-8').write('\n'.join(out)+'\n')
