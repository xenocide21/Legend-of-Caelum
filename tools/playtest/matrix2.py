import json,sys
sys.path.insert(0,'/tmp/pt')
from run import run
# (name, map, enemy, [levels], wpn, arm)
T=[('Barrow Wight',9,6,[5,7],3,6),('Iron Golem',15,7,[8,10],6,10),('Hydra',22,8,[9,11],6,10),('Ankhar',27,13,[12,14],8,14),
('Guildmaster',30,14,[13,15],8,14),('Vesper',37,15,[17,19],10,16),('Frost Wyrm',39,18,[19,22],12,20),('Malachor',47,21,[23,26],14,22),
('Shadow Malachor (Citadel B6)',53,21,[28,34,40],16,26),('Ancient Wyrm',57,27,[44,52,60],20,35)]
out={}
for name,mp,en,lv,w,a in T:
    out[name]=[]
    for L in lv:
        r=run(mp,en,L,w,a)
        out[name].append((L,)+r)
        print(name,L,r,flush=True)
        json.dump(out,open('/tmp/pt/matrix2.json','w'))
