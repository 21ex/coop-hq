"""Posts new good-fit postings to Discord. Usage: notify.py old.json new.json site_url. Needs DISCORD_WEBHOOK."""
import json,os,sys,urllib.request
old,new,site=sys.argv[1:4]; hook=os.environ.get('DISCORD_WEBHOOK','').strip(); least=int(os.environ.get('MIN_SCORE') or 60)
try: seen={x['id'] for x in json.load(open(old))['items']}
except (OSError,ValueError,KeyError): seen=set()
fresh=[x for x in json.load(open(new))['items'] if x['id'] not in seen and x['score']>=least] if seen else []
print(len(fresh),'new postings scoring',least,'or more')
if fresh and hook:
    esc=lambda t:t.replace('[','(').replace(']',')').replace('*','')
    lines=[f"**{x['score']}** [{esc(x['co'])}: {esc(x['role'])}]({x['url'].replace(')','%29')})\n{esc(x['loc'])[:70]} · {x['track']} · posted {x['posted']}" for x in fresh]
    text=''
    for l in lines[:12]:
        if len(text)+len(l)>3800: break
        text+=l+'\n'
    body={'username':'Co-op HQ','allowed_mentions':{'parse':[]},'embeds':[{'title':f"{len(fresh)} new posting{'s' if len(fresh)>1 else ''} that fit",'url':site+'#postings','description':text+(f"\nand {len(lines)-text.count(chr(10))//2} more on your site" if len(lines)*2>text.count(chr(10)) else ''),'color':0xffc93f}]}
    r=urllib.request.Request(hook,json.dumps(body).encode(),{'Content-Type':'application/json','User-Agent':'co-op-hq (github actions, 1.0)'})
    urllib.request.urlopen(r,timeout=20); print('sent to Discord')
elif fresh: print('No DISCORD_WEBHOOK secret, so nothing was sent')
