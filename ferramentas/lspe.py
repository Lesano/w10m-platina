"""Desmonta um .sys/.dll/.exe ARM32 (Thumb-2): lspe.py ficheiro saida.lst
Os enderecos da lista sao RVA. Ver um pedaco: ver.py saida.lst inicio fim (hex)"""
import struct,sys,re
sys.path.insert(0,sys.path[0]);import thumb as td
f=sys.argv[1];d=open(f,'rb').read();pe=struct.unpack_from('<I',d,60)[0];o=pe+24;t=o+struct.unpack_from('<H',d,pe+20)[0]
base=struct.unpack_from('<I',d,o+28)[0]
S=[(d[t+40*i:t+40*i+8].rstrip(b'\0').decode(),)+struct.unpack_from('<IIII',d,t+40*i+8)+(struct.unpack_from('<I',d,t+40*i+36)[0],) for i in range(struct.unpack_from('<H',d,pe+6)[0])]
def off(r):
    for _,vs,va,rs,ro,_ in S:
        if va<=r<va+max(vs,rs):return r-va+ro
def cs(r):q=off(r);return d[q:d.index(b'\0',q)].decode('latin1')
I={};q=off(struct.unpack_from('<I',d,o+104)[0])
while 1:
    a,_,_,nm,ft=struct.unpack_from('<5I',d,q);q+=20
    if not nm:break
    i=0
    while 1:
        v=struct.unpack_from('<I',d,off(a or ft)+4*i)[0]
        if not v:break
        I[base+ft+4*i]=cs(v+2) if v>>31==0 else 'ord%d'%(v&0xffff);i+=1
q=off(struct.unpack_from('<I',d,o+96+24)[0]);n=struct.unpack_from('<I',d,o+96+28)[0]//8
F={base+(struct.unpack_from('<I',d,q+8*i)[0]&~1) for i in range(n)}
def nam(v):
    if v in I:return I[v]
    r=v-base
    k=off(r) if 0<r<len(d)*2 else None
    if k is None:return ''
    w=d[k:k+60]
    if len(w)>8 and all(32<=w[j]<127 and w[j+1]==0 for j in(0,2,4)):return 'L"%s"'%w.decode('utf-16le','ignore').split('\0')[0]
    if len(w)>8 and all(32<=c<127 for c in w[:5]):return '"%s"'%w.split(b'\0')[0].decode('latin1')
    return ''
out=open(sys.argv[2],'w')
for sn,vs,va,rs,ro,fl in S:
    if not fl&0x20000000:continue
    a=0;b=d[ro:ro+min(vs,rs)];g={}
    while a<len(b)-1:
        A=base+va+a
        if A in F:out.write('\n== sub_%x\n'%(A-base));g={}
        try:n,s=td.dis(b,a,A)
        except Exception:n,s=2,"?"
        c=""
        m=re.match(r'mov[wt] (\w+), #(\S+)',s)
        if m:
            v=int(m[2],16)
            if s[3]=='w':g[m[1]]=v
            elif m[1] in g:v|=0;v=g[m[1]]|v<<16;c=' ; =%x %s'%(v,nam(v))
        m=re.search(r'@ (0x\w+)',s)
        if m:
            k=off(int(m[1],16)-base)
            if k:v=struct.unpack_from('<I',d,k)[0];c=' ; =%x %s'%(v,nam(v))
        out.write('%x %s%s\n'%(A-base,re.sub(r'(b\w*(?:\.w)?|bl|cbn?z \w+,) (0x\w+)$',lambda m:m[1]+' %x'%(int(m[2],16)-base),s) if 1 else s,c));a+=n
print(hex(base),len(F),len(I))
