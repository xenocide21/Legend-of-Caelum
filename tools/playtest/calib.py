import sys,json
sys.path.insert(0,'/tmp/pt')
import balance as B
from run import run
BOSS={'wight':('Barrow Wight',9,6),'golem':('Iron Golem',15,7),'hydra':('Hydra',22,8),'ankhar':('Ankhar',27,13),'guild':('Guildmaster',30,14),
'vesper':('Vesper',37,15),'frost':('Frost Wyrm',39,18),'malachor':('Malachor',47,21),'cwight':('Citadel Wight',48,6),'cmal':('Citadel Malachor',53,21),'wyrm':('Elder Wyrm',57,27),'cgolem':('Citadel Golem',49,7),'chydra':('Citadel Hydra',50,8),'cankhar':('Citadel Ankhar',51,13),'cfrost':('Citadel Frost Wyrm',52,18),
'noct1':('Nocthar I',55,22),'noct2':('Nocthar II',55,23),'noct3':('Nocthar III',55,24),'gk':('Green Knight',56,25),'kraken':('Kraken',17,26),'morrow':('Black Moon',55,28)}
SF={'noct1','noct2','noct3','gk','kraken','morrow'}
TARGET=float(sys.argv[2]) if len(sys.argv)>2 else 30
def score(k,s):
    name,mp,en=BOSS[k]; L=B.PSEUDO[en] if k in SF else B.NL[mp]
    w,a,m=B.interp(B.GEAR,L)
    hpx=round(100*s); atkx=round(100*(1+0.5*(s-1)))
    r=run(mp,en,L,round(w*0.7),round(a*0.75),tag=f'c_{k}_{hpx}',party=('TEST_TWO' if L<10 else 'TEST_PARTY'),hpx=hpx,atkx=atkx,sf=(k in SF))
    return r
for k in sys.argv[1].split(','):
    lo,hi=0.25,4.0; log=[]
    for it in range(6):
        s=(lo*hi)**0.5
        r=score(k,s); left=r[2] if r[0]=='WIN' else 0
        log.append((round(s,2),r[0],left))
        if left>TARGET: lo=s
        else: hi=s
        print(k,round(s,2),r,flush=True)
    print('RESULT',k,'s=',round((lo*hi)**0.5,2),log,flush=True)
