import json,sys
sys.path.insert(0,'/tmp/pt')
import importlib, balance as B
from run import run
T=[('Barrow Wight',9,6,B.NL[9]),('Iron Golem',15,7,15),('Hydra',22,8,21),('Ankhar',27,13,27),('Guildmaster',30,14,29),('Vesper',37,15,36),
('Frost Wyrm',39,18,39),('Malachor',47,21,46),('Citadel Wight B1',48,6,46),('Citadel Malachor B6',53,21,50),('Elder Wyrm',57,27,B.NL[57])]
SFB=[('Nocthar I',55,22,B.PSEUDO[22]),('Nocthar II',55,23,B.PSEUDO[23]),('Nocthar III',55,24,B.PSEUDO[24]),('Green Knight',56,25,B.PSEUDO[25]),('Kraken',17,26,B.PSEUDO[26]),('Black Moon',55,28,B.PSEUDO[28])]
T=T+SFB
offs=[int(x) for x in sys.argv[1].split(',')] if len(sys.argv)>1 else [0]
tag=sys.argv[2] if len(sys.argv)>2 else 'm4'
poor=len(sys.argv)>3 and sys.argv[3]=='poor'
out={}
for name,mp,en,nl in T:
    for o in offs:
        L=max(1,nl+o)
        w,a,mg=B.interp(B.GEAR,(L-10 if poor else L))
        r=run(mp,en,L,round(w*0.7),round(a*0.75),tag=f'{tag}_{mp}_{L}_{abs(o)}',party=('TEST_TWO' if L<10 else 'TEST_PARTY'),sf=(en>=22 and en!=27))
        out.setdefault(name,[]).append((L,)+r)
        print(name,'L',L,r,flush=True)
        json.dump(out,open(f'/tmp/pt/{tag}.json','w'))
