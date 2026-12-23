#!/usr/bin/env python3
"""Live LoC/language audit over VFS mounts + canonical checkouts. Read-only."""
import os, json, subprocess, collections, sys, time
LANG={'.rs':'Rust','.py':'Python','.soil':'Soil','.lisp':'Lisp','.scm':'Scheme','.js':'JavaScript','.ts':'TypeScript','.tsx':'TypeScript','.jsx':'JavaScript','.go':'Go','.c':'C','.h':'C','.cpp':'C++','.cc':'C++','.swift':'Swift','.kt':'Kotlin','.java':'Java','.sh':'Shell','.lua':'Lua','.md':'Markdown','.toml':'TOML','.json':'JSON','.yaml':'YAML','.yml':'YAML','.html':'HTML','.css':'CSS','.wit':'WIT','.zig':'Zig','.ml':'OCaml','.hs':'Haskell','.ex':'Elixir','.erl':'Erlang','.rb':'Ruby','.php':'PHP','.sql':'SQL','.kicad_pcb':'KiCad','.kicad_sch':'KiCad'}
SKIP={'target','node_modules','.git','vendor','dist','build','.next','__pycache__','Pods','DerivedData'}
def scan(root):
    by=collections.Counter(); files=collections.Counter(); test=collections.Counter(); total=0
    for dp,dns,fns in os.walk(root):
        dns[:]=[d for d in dns if d not in SKIP and not d.startswith('.git')]
        for fn in fns:
            ext=os.path.splitext(fn)[1].lower()
            lang=LANG.get(ext)
            if not lang: continue
            p=os.path.join(dp,fn)
            try:
                with open(p,'rb') as f: data=f.read()
            except Exception: continue
            if b'\x00' in data[:4096]: continue
            lines=data.count(b'\n')
            by[lang]+=lines; files[lang]+=1; total+=lines
            if '/test' in p or fn.startswith('test_') or fn.endswith('_test.rs') or '/tests/' in p:
                test[lang]+=lines
    return {"total_lines":total,"by_language":dict(by.most_common()),"files":dict(files.most_common()),"test_lines":dict(test.most_common())}
def growth(repo,days=30):
    try:
        out=subprocess.check_output(['git','-C',repo,'log',f'--since={days} days ago','--numstat','--format=%ad','--date=short'],text=True,timeout=120,stderr=subprocess.DEVNULL)
    except Exception as e:
        return {"error":str(e)}
    add=dele=0; byday=collections.defaultdict(lambda:[0,0]); bylang=collections.defaultdict(lambda:[0,0])
    day=None
    for line in out.splitlines():
        if len(line)==10 and line[4]=='-': day=line; continue
        parts=line.split('\t')
        if len(parts)!=3 or parts[0]=='-': continue
        a,d,path=int(parts[0]),int(parts[1]),parts[2]
        if any(s in path.split('/') for s in SKIP): continue
        add+=a; dele+=d
        if day: byday[day][0]+=a; byday[day][1]+=d
        lang=LANG.get(os.path.splitext(path)[1].lower(),'Other')
        bylang[lang][0]+=a; bylang[lang][1]+=d
    return {"days":days,"added":add,"deleted":dele,"net":add-dele,
            "consolidation_ratio":round(dele/add,3) if add else None,
            "by_language":{k:{"added":v[0],"deleted":v[1],"net":v[0]-v[1]} for k,v in sorted(bylang.items(),key=lambda x:-x[1][0])[:12]},
            "by_day":{k:{"added":v[0],"deleted":v[1]} for k,v in sorted(byday.items())}}
args=sys.argv[1:]
prom='--prom' in args
roots=[a for a in args if not a.startswith('--')]
result={"generated_at":time.strftime('%Y-%m-%dT%H:%M:%S%z'),"method":"line count over live VFS FUSE mounts + canonical checkouts; generated/vendor/target/node_modules excluded; test lines labelled; Soil counted by extension (fallback counter)","roots":{}}
for r in roots:
    if os.path.isdir(r):
        s=scan(r)
        if os.path.isdir(os.path.join(r,'.git')):
            s['growth_30d']=growth(r,30); s['growth_7d']=growth(r,7)
        result['roots'][r]=s
if prom:
    # Prometheus textfile exposition: realtime producer writes this where
    # node_exporter/prom scrape it; labels carry root basename as desktop.
    print('# HELP arborist_loc_lines Live lines by language over VFS/gitmycd roots')
    print('# TYPE arborist_loc_lines gauge')
    for r,s in result['roots'].items():
        desktop=os.path.basename(os.path.abspath(r)) or r
        for lang,lines in s['by_language'].items():
            print(f'arborist_loc_lines{{desktop="{desktop}",language="{lang}"}} {lines}')
        print(f'arborist_loc_total_lines{{desktop="{desktop}"}} {s["total_lines"]}')
        for w in ('growth_7d','growth_30d'):
            g=s.get(w)
            if g and 'added' in g:
                window=w.replace('growth_','')
                print(f'arborist_growth_added{{desktop="{desktop}",window="{window}"}} {g["added"]}')
                print(f'arborist_growth_deleted{{desktop="{desktop}",window="{window}"}} {g["deleted"]}')
                if g['consolidation_ratio'] is not None:
                    print(f'arborist_consolidation_ratio{{desktop="{desktop}",window="{window}"}} {g["consolidation_ratio"]}')
    print(f'arborist_loc_generated_timestamp_seconds {int(time.time())}')
else:
    print(json.dumps(result,indent=1))
