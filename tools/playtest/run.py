import subprocess,sys,json,os
def run(mapid,enemy,lvl,wpn,arm,caps=0,frames=14000,tag=None,party='TEST_PARTY',hpx=100,atkx=100,sf=None):
    tag=tag or f'{mapid}_{enemy}_{lvl}'
    flags=f"-D{party} -DTEST_NOMUSIC -DTEST_CALM -DTEST_LVL={lvl} -D{'TEST_SF' if sf else 'TEST_FIGHT'}={enemy} -DTEST_WPN={wpn} -DTEST_ARM={arm} -DTEST_HPX={hpx} -DTEST_ATKX={atkx}"+(" -DTEST_CAPS" if caps else "")
    gbc=f'/tmp/pt/f_{tag}.gbc'
    r=subprocess.run(['/home/claude/caelum/testbuild_p.sh',f'{mapid},255,0,0',gbc,flags,tag],capture_output=True,text=True)
    if 'overflow' in (r.stdout+r.stderr).lower(): return ('OVERFLOW',0,0,0,'')
    s='60\n5 START\n40\n5 START\n150\n'
    n=frames//25
    s+=''.join('4 A\n21\n' for _ in range(n))
    s+='dump db50 16 -1 %s/r_%s.bin\n'%('/tmp/pt',tag)
    open(f'/tmp/pt/s_{tag}.txt','w').write(s)
    subprocess.run(['/home/claude/tools/mgrun',gbc,f'/tmp/pt/s_{tag}.txt',f'/tmp/pt/o_{tag}_'],capture_output=True)
    d=open(f'/tmp/pt/r_{tag}.bin','rb').read()
    os.remove(gbc)
    if d[0]==0: return ('TIMEOUT',0,0,0,'')
    res=['WIN','RAN','LOSS'][d[0]-1]; st=d[2]|d[3]<<8; en=d[4]|d[5]<<8
    hs=d[6]|d[7]<<8; hm=d[8]|d[9]<<8
    return (res,(en-st)&0xFFFF,round(100*hs/max(1,hm)),d[10],'id%d x%d'%(d[11],d[12]))
if __name__=='__main__':
    m,e,l,w,a=map(int,sys.argv[1:6]); print(run(m,e,l,w,a,int(sys.argv[6]) if len(sys.argv)>6 else 0))
