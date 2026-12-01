import sys,json
sys.path.insert(0,'/tmp/pt')
import balance as B
from run import run
M=[('Slime Vale',1,0),('Skeleton Barrow B1',7,4),('Goblin Mines B1',12,2),('Bat Mines B3',14,5),('Slime Fen B1',19,0),('Skeleton Fen B2',20,4),('Mummy Tomb B1',23,11),('Scarab Tomb B3',25,12),
('Snowwolf Frostlands',31,16),('Icebat Frostspire B2',35,17),('Snowwolf Frostspire B3',36,16),('Harpy Skyreach',41,19),('Cultist Sanctum B2',44,20),('Cultist Citadel B3',50,20),('Harpy Citadel B5',52,19)]
for name,mp,en in M:
    L=B.NL[mp]; w,a,m=B.interp(B.GEAR,L)
    r=run(mp,en,L,round(w*0.7),round(a*0.75),tag=f'mob_{mp}_{en}',party=('TEST_TWO' if L<10 else 'TEST_PARTY'))
    print(name,'L',L,r,flush=True)
