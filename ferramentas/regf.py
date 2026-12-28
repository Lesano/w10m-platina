"""Le hives do registo do Windows sem montar nada: h=H("SYSTEM"); h.vals(h.path("ControlSet001\\\\Services\\\\pltouch"))"""
import struct
class H:
    def __init__(s,p): s.d=open(p,'rb').read() if isinstance(p,str) else p; s.r=struct.unpack_from('<I',s.d,36)[0]
    def c(s,o):
        o+=4096; n=-struct.unpack_from('<i',s.d,o)[0]; return s.d[o+4:o+n]
    def nm(s,o):
        k=s.c(o); n=struct.unpack_from('<H',k,72)[0]; f=struct.unpack_from('<H',k,2)[0]
        return k[76:76+n].decode('latin1' if f&32 else 'utf-16le')
    def li(s,o):
        k=s.c(o);t=k[:2];n=struct.unpack_from('<H',k,2)[0];r=[]
        for i in range(n):
            if t in(b'lf',b'lh'): r.append(struct.unpack_from('<I',k,4+8*i)[0])
            elif t==b'li': r.append(struct.unpack_from('<I',k,4+4*i)[0])
            else: r+=s.li(struct.unpack_from('<I',k,4+4*i)[0])
        return r
    def sub(s,o):
        k=s.c(o); n=struct.unpack_from('<I',k,20)[0]
        return {s.nm(x).lower():x for x in s.li(struct.unpack_from('<I',k,28)[0])} if n else {}
    def vals(s,o,off=0):
        k=s.c(o); n,l=struct.unpack_from('<II',k,36); r={}
        if n:
            L=s.c(l)
            for i in range(n):
                vo=struct.unpack_from('<I',L,4*i)[0]
                v=s.c(vo); nl,sz,of,t,f=struct.unpack_from('<HIIIH',v,2)
                name=v[20:20+nl].decode('latin1' if f&1 else 'utf-16le').lower()
                dat=v[8:12][:sz&0x7fffffff] if sz>>31 else s.c(of)[:sz]
                if t in(1,2): dat=dat.decode('utf-16le','replace').rstrip('\0')
                elif t==4: dat=struct.unpack('<I',dat)[0]
                elif t==7: dat=dat.decode('utf-16le','replace').strip('\0').split('\0')
                r[name]=(dat,4096+vo+4+8,sz) if off else dat
        return r
    def path(s,p):
        o=s.r
        for x in p.split('\\'):
            o=s.sub(o)[x.lower()]
        return o
