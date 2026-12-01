import re,glob,json,collections
G='/home/claude/caelum/src/gen/'
logic={}
for f in glob.glob(G+'bank*.c'):
    s=open(f).read()
    for m in re.finditer(r'const uint8_t (m\d+_logic)\[(\d+)\] = \{(.*?)\};',s,re.S):
        logic[m.group(1)]=[int(x,16) for x in re.findall(r'0x[0-9A-Fa-f]{2}',m.group(3))]
ev=open(G+'events.c').read()
events={}
for m in re.finditer(r'const Event (m\d+_events)\[\d+\] = \{(.*?)\};\n',ev,re.S):
    rows=[]
    for r in re.finditer(r'\{(\d+), (\d+), (\d+), (\d+), (\d+), "((?:[^"\\]|\\.)*)"\}',m.group(2)):
        rows.append(tuple(int(r.group(i)) for i in range(1,6))+(r.group(6),))
    events[m.group(1)]=rows
meta=open(G+'meta.c').read()
types={};spawns={}
for m in re.finditer(r'const ActorType (m\d+_types)\[\] = \{(.*?)\};\n',meta,re.S):
    types[m.group(1)]=[(int(a[0]),int(a[1]),int(a[2]),int(a[3]),int(a[4]),int(a[5]),int(a[6]),int(a[7]),int(a[8]),int(a[9]),a[10]) for a in re.findall(r'\{(\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), "([^"]*)"\}',m.group(2))]
for m in re.finditer(r'const Spawn (m\d+_spawns)\[\] = \{(.*?)\};\n',meta,re.S):
    spawns[m.group(1)]=[tuple(map(int,a)) for a in re.findall(r'\{(\d+), (\d+), (\d+), (\d+), (\d+), (\d+)\}',m.group(2))]
names={m.group(1):m.group(2) for m in re.finditer(r'const char (m\d+_name)\[\] = "([^"]*)"',meta)}
i=meta.index('maps[NMAPS]')
rows=[l for l in meta[i:].split('\n') if l.strip().startswith('{')][:58]
M=[]
for k,r in enumerate(rows):
    f=[x.strip() for x in r.strip().rstrip(',').strip('{}').split(',')]
    n=int(f[0])
    lg=f[9]; ev_=[x for x in f if x.endswith('_events')][0]
    ty=[x for x in f if x.endswith('_types')][0]; sp=[x for x in f if x.endswith('_spawns')][0]; nm=[x for x in f if x.endswith('_name')][0]
    j=f.index(ev_)
    su,sv,sd=int(f[j+1]),int(f[j+2]),int(f[j+3])
    M.append(dict(id=k,n=n,logic=logic[lg],events=events[ev_],types=types[ty],spawns=spawns[sp],name=names[nm],start=(su,sv)))
import pickle; pickle.dump(M,open('/tmp/pt/maps.pkl','wb'))
print(len(M),[ (m['id'],m['name'],m['n'],len(m['events']),len(m['spawns'])) for m in M[:4]])
