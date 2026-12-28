"""Le um DTB: dtb.py platina.dtb [texto]  (mostra os nos cujo caminho contem o texto)"""
import struct,sys
def parse(b):
    so,st=struct.unpack_from('>II',b,8);o=so;stack=[];T={};path=[]
    def s(n):
        e=b.index(b'\0',st+n);return b[st+n:e].decode()
    while 1:
        t,=struct.unpack_from('>I',b,o);o+=4
        if t==1:
            e=b.index(b'\0',o);path.append(b[o:e].decode());o=(e+4)&~3;T['/'.join(path)]={}
        elif t==2: path.pop()
        elif t==3:
            l,n=struct.unpack_from('>II',b,o);o+=8;T['/'.join(path)][s(n)]=b[o:o+l];o=(o+l+3)&~3
        elif t==9:break
    return T
def f(v):
    if v and v[-1]==0 and all(32<=c<127 or c==0 for c in v) and v[0]:return repr(v.decode())
    return ' '.join('%x'%x for x in struct.unpack('>%dI'%(len(v)//4),v)) if len(v)%4==0 else v.hex()
if __name__=='__main__':
    if len(sys.argv)<2: sys.exit(__doc__)
    for p,v in parse(open(sys.argv[1],'rb').read()).items():
        if len(sys.argv)<3 or sys.argv[2] in p:
            print(p)
            for a,b in v.items(): print('   ',a,f(b)[:200])
