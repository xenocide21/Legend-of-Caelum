import pickle,collections
src=open('reach.py').read().split('# graph exploration')[0]
src=src.replace("            if g&1: continue","            if g&1 and (a,b) not in doors: continue")
src=src.replace("def walk(m,start,water_ok=False):\n    bl=blocked(m)","def walk(m,start,water_ok=False,extra=()):\n    bl=blocked(m); doors={(u,v) for (t,u,v,d,da,r) in m['spawns'] if m['types'][t][0]==4}")
src=src.replace("seen={start:0}; q=collections.deque([start])","seen={start:0}; q=collections.deque([start])\n    for x in extra:\n        if x not in seen: seen[x]=0; q.append(x)")
exec(src)
maps={m['id']:m for m in M}
ET={i:ev_tiles(maps[i]) for i in maps}
def adj(t,seen): return t in seen or any((t[0]+du,t[1]+dv) in seen for du,dv in((1,0),(-1,0),(0,1),(0,-1)))
done=set();work=[(0,maps[0]['start'])];enter=collections.defaultdict(set)
enter[0].add(maps[0]['start']); reached_ev=collections.defaultdict(set); steps={}
while work:
    mid,pos=work.pop()
    if (mid,pos) in done: continue
    done.add((mid,pos)); m=maps[mid]
    seen=walk(m,pos,water_ok=True)
    # minecart networks: once any cart is reachable, every cart tile becomes a start
    carts=[t for eid,ts in ET[mid].items() if m['events'][eid-1][0]==5 for t in ts]
    if any(adj(t,seen) for t in carts):
        seen=walk(m,pos,water_ok=True,extra=carts)
    for eid,tiles in ET[mid].items():
        e=m['events'][eid-1]
        if not any(adj(t,seen) for t in tiles): continue
        reached_ev[mid].add(eid)
        if e[0] in (1,7,11) and e[1]<58:
            enter[e[1]].add((e[2],e[3])); work.append((e[1],(e[2],e[3])))
print(len(enter),'missing',sorted(set(range(58))-set(enter)))
for mid in sorted(enter):
    m=maps[mid]; tot=[ (eid,m['events'][eid-1][0],m['events'][eid-1][1]) for eid in ET[mid] if eid not in reached_ev[mid] and m['events'][eid-1][0] in (1,7,11)]
    if tot: print(mid,m['name'],'unreached warps:',tot)
