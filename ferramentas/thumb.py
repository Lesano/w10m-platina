import struct
R=['r%d'%i for i in range(11)]+['r11','r12','sp','lr','pc']
CC='eq ne hs lo mi pl vs vc hi ls ge lt gt le'.split()
def sx(v,b): return v-(1<<b) if v>>(b-1)&1 else v
def imm12(i):
    if i>>10==0:
        b=i&255;return [b,b<<16|b,b<<24|b<<8,b*0x01010101][i>>8]
    r=i>>7;x=0x80|i&0x7f;return (x>>r|x<<(32-r))&0xffffffff
def rl(m): return '{'+','.join(R[i] for i in range(16) if m>>i&1)+'}'
def sh(t,n):
    if t==0 and n==0:return ''
    if t==3 and n==0:return ', rrx'
    return ', %s #%d'%(['lsl','lsr','asr','ror'][t],n or 32)
def dis(b,o,a):
    h=struct.unpack_from('<H',b,o)[0]
    if h>>11 in(29,30,31):
        if o+4>len(b): return 4,'?'
        return 4,d32(h,struct.unpack_from('<H',b,o+2)[0],a)
    return 2,d16(h,a)
def d16(h,a):
    x=h>>11;d=h&7;n=h>>3&7;m=h>>6&7;i5=h>>6&31;D=h>>8&7;i8=h&255
    if x<3:
        if x==0 and i5==0:return 'movs %s, %s'%(R[d],R[n])
        return '%s %s, %s, #%d'%(['lsls','lsrs','asrs'][x],R[d],R[n],i5 or 32)
    if x==3:
        op=['adds','subs'][h>>9&1];return '%s %s, %s, %s'%(op,R[d],R[n],'#%#x'%m if h>>10&1 else R[m])
    if x<8:
        op=['movs','cmp','adds','subs'][x-4];return '%s %s, #%#x'%(op,R[D],i8)
    if h>>10==16:
        return '%s %s, %s'%('ands eors lsls lsrs asrs adcs sbcs rors tst rsbs cmp cmn orrs muls bics mvns'.split()[h>>6&15],R[d],R[n])
    if h>>10==17:
        op=h>>8&3;rm=h>>3&15;rd=d|(h>>4&8)
        if op==3:return ('blx ' if h>>7&1 else 'bx ')+R[rm]
        return '%s %s, %s'%(['add','cmp','mov'][op],R[rd],R[rm])
    if x==9:return 'ldr %s, [pc] @ %#x'%(R[D],((a+4)&~3)+i8*4)
    if h>>12==5:return '%s %s, [%s, %s]'%('str strh strb ldrsb ldr ldrh ldrb ldrsh'.split()[h>>9&7],R[d],R[n],R[m])
    if h>>12 in(6,7,8):
        k=h>>12;op=[['str','ldr'],['strb','ldrb'],['strh','ldrh']][k-6][h>>11&1];return '%s %s, [%s, #%#x]'%(op,R[d],R[n],i5*[4,1,2][k-6])
    if h>>12==9:return '%s %s, [sp, #%#x]'%(['str','ldr'][h>>11&1],R[D],i8*4)
    if h>>12==10:
        return 'adr %s, %#x'%(R[D],((a+4)&~3)+i8*4) if not h>>11&1 else 'add %s, sp, #%#x'%(R[D],i8*4)
    if h>>8==0xb0:return '%s sp, #%#x'%(['add','sub'][h>>7&1],(h&127)*4)
    if h>>12==11 and h>>8&5==1:
        return '%s %s, %#x'%(['cbz','cbnz'][h>>11&1],R[d],a+4+((h>>9&1)<<6|(h>>3&31)<<1))
    if h>>8==0xb2:return '%s %s, %s'%(['sxth','sxtb','uxth','uxtb'][h>>6&3],R[d],R[n])
    if h>>9==0x5a:return 'push '+rl(i8|(h>>8&1)<<14)
    if h>>9==0x5e:return 'pop '+rl(i8|(h>>8&1)<<15)
    if h>>8==0xba and m!=2 and i5&3!=2:return '%s %s, %s'%(['rev','rev16','','revsh'][h>>6&3],R[d],R[n])
    if h>>8==0xbe:return 'bkpt #%#x'%i8
    if h>>8==0xbf:
        if not h&15:return ['nop','yield','wfe','wfi','sev'][h>>4&15] if h>>4&15<5 else 'hint'
        c=h>>4&15;mk=h&15;s='';l=0
        while not mk>>l&1:l+=1
        for j in range(3,l,-1):s+='t' if (mk>>j&1)==(c&1) else 'e'
        return 'it%s %s'%(s,CC[c] if c<14 else 'al')
    if h>>12==12:return '%s %s!, %s'%(['stm','ldm'][h>>11&1],R[D],rl(i8))
    if h>>12==13:
        c=h>>8&15
        if c>13:return ['udf','svc'][c-14]+' #%#x'%i8
        return 'b%s %#x'%(CC[c],a+4+sx(i8,8)*2)
    if x==28:return 'b %#x'%(a+4+sx(h&2047,11)*2)
    return '?%04x'%h
DP='and bic orr orn eor ? pkh ? add ? adc sbc ? sub rsb ?'.split()
def dp(op,s,n,d,t):
    nm=DP[op];S='s' if s else ''
    if d==15 and s and op in(0,4,8,13):return '%s.w %s, %s'%({0:'tst',4:'teq',8:'cmn',13:'cmp'}[op],R[n],t)
    if n==15 and op in(2,3):return '%s%s.w %s, %s'%(['mov','mvn'][op-2],S,R[d],t)
    return '%s%s.w %s, %s, %s'%(nm,S,R[d],R[n],t)
def d32(h,g,a):
    n=h&15;d=g>>8&15;t=g>>12;m=g&15
    if h>>11==30:
        if g>>15:
            S=h>>10&1;J1=g>>13&1;J2=g>>11&1
            if g>>12&5==0:
                if h>>7&7!=7:
                    c=h>>6&15;return 'b%s.w %#x'%(CC[c] if c<14 else '??',a+4+sx(S<<20|J2<<19|J1<<18|(h&63)<<12|(g&2047)<<1,21))
                if h==0xf3bf:return {4:'dsb',5:'dmb',6:'isb',2:'clrex'}.get(g>>4&15,'?bar')
                return '?sys %04x%04x'%(h,g)
            I1=1^J1^S;I2=1^J2^S;v=sx(S<<24|I1<<23|I2<<22|(h&1023)<<12|(g&2047)<<1,25)
            k=g>>12&5
            if k==4:return 'blx %#x'%(((a+4)&~3)+v)
            return ('bl %#x' if k==5 else 'b.w %#x')%(a+4+v)
        i=(h>>10&1)<<11|(g>>12&7)<<8|g&255
        if not h>>9&1:return dp(h>>5&15,h>>4&1,n,d,'#%#x'%imm12(i))
        o=h>>4&31;w=(g>>12&7)<<2|g>>6&3;wd=(g&31)
        if o==0:return 'adr.w %s, %#x'%(R[d],((a+4)&~3)+i) if n==15 else 'addw %s, %s, #%#x'%(R[d],R[n],i)
        if o==10:return 'adr.w %s, %#x'%(R[d],((a+4)&~3)-i) if n==15 else 'subw %s, %s, #%#x'%(R[d],R[n],i)
        if o==4:return 'movw %s, #%#x'%(R[d],n<<12|i)
        if o==12:return 'movt %s, #%#x'%(R[d],n<<12|i)
        if o==22:return ('bfc %s, #%d, #%d'%(R[d],w,wd-w+1)) if n==15 else 'bfi %s, %s, #%d, #%d'%(R[d],R[n],w,wd-w+1)
        if o in(20,28):return '%s %s, %s, #%d, #%d'%('sbfx' if o==20 else 'ubfx',R[d],R[n],w,wd+1)
        return '?%04x%04x'%(h,g)
    if h>>9==0x74:
        if h>>6&1:
            if h&0xff0==0x8d0 or h>>4&15==13 and h>>8==0xe8:
                if g>>4&15 in(0,1):return 'tb%s [%s, %s]'%('bh'[g>>4&1],R[n],R[m])
                return 'ldrex%s %s, [%s]'%({4:'b',5:'h',7:'d'}.get(g>>4&15,'?'),R[t],R[n])
            if h>>4==0xe85:return 'ldrex %s, [%s, #%#x]'%(R[t],R[n],(g&255)*4)
            if h>>4==0xe84:return 'strex %s, %s, [%s, #%#x]'%(R[d],R[t],R[n],(g&255)*4)
            if h>>4==0xe8c:return 'strex%s %s, %s, [%s]'%({4:'b',5:'h',7:'d'}.get(g>>4&15,'?'),R[m],R[t],R[n])
            i=(g&255)*4*(1 if h>>7&1 else -1);op=['strd','ldrd'][h>>4&1]
            return '%s %s, %s, [%s%s'%(op,R[t],R[d],R[n],(', #%#x]%s'%(i,'!' if h>>5&1 else '')) if h>>8&1 else '], #%#x'%i)
        L=h>>4&1;db=h>>7&3==2
        if h==0xe92d:return 'push.w '+rl(g)
        if h==0xe8bd:return 'pop.w '+rl(g)
        return '%s%s.w %s%s, %s'%(['stm','ldm'][L],'db' if db else '',R[n],'!' if h>>5&1 else '',rl(g))
    if h>>9==0x75:return dp(h>>5&15,h>>4&1,n,d,R[m]+sh(g>>4&3,(g>>12&7)<<2|g>>6&3)) if not(n==15 and h>>5&15==2 and (g>>4&3 or g>>6&3 or g>>12&7)) else '%s%s.w %s, %s, #%d'%(['lsl','lsr','asr','ror'][g>>4&3],'s' if h>>4&1 else '',R[d],R[m],((g>>12&7)<<2|g>>6&3) or 32)
    if h>>9==0x7c:
        sz=h>>5&3;L=h>>4&1;sg=h>>8&1
        nm=('ldr' if L else 'str')+('s' if sg else '')+['b','h','','?'][sz]
        if L and t==15 and sz!=2:return 'pld'
        if n==15:return '%s.w %s, [pc] @ %#x'%(nm,R[t],((a+4)&~3)+((g&4095) if h>>7&1 else -(g&4095)))
        if h>>7&1:return '%s.w %s, [%s, #%#x]'%(nm,R[t],R[n],g&4095)
        if g>>11&1:
            P,U,W=g>>10&1,g>>9&1,g>>8&1;v=(g&255)*(1 if U else -1)
            if n==13 and nm=='ldr' and not P and v==4:return 'pop.w {%s}'%R[t]
            if n==13 and nm=='str' and P and W and v==-4:return 'push.w {%s}'%R[t]
            return '%s %s, [%s%s'%(nm,R[t],R[n],', #%#x]%s'%(v,'!' if W else '') if P else '], #%#x'%v)
        return '%s.w %s, [%s, %s%s]'%(nm,R[t],R[n],R[m],', lsl #%d'%(g>>4&3) if g>>4&3 else '')
    if h>>8==0xfa:
        o=h>>4&15
        if g>>7&1==0:return '%s%s.w %s, %s, %s'%(['lsl','lsr','asr','ror'][o>>1],'s' if o&1 else '',R[d],R[n],R[m])
        if o<6 and n==15:return '%s.w %s, %s'%(['sxth','uxth','sxtb16','uxtb16','sxtb','uxtb'][o],R[d],R[m])
        if o==11:return 'clz %s, %s'%(R[d],R[m])
        return '?%04x%04x'%(h,g)
    if h>>8==0xfb:
        o=h>>4&15;k=g>>4&15
        if o==0:return ('mul %s, %s, %s'%(R[d],R[n],R[m]) if t==15 else '%s %s, %s, %s, %s'%(['mla','mls'][k&1],R[d],R[n],R[m],R[t]))
        if o in(8,10):return '%s %s, %s, %s, %s'%('smull' if o==8 else 'umull',R[t],R[d],R[n],R[m])
        if o in(9,11):return '%s %s, %s, %s'%('sdiv' if o==9 else 'udiv',R[d],R[n],R[m])
        if o==14:return 'umlal %s, %s, %s, %s'%(R[t],R[d],R[n],R[m])
    if h>>8==0xee and g>>8&14==14:return '%s p15, %d, %s, c%d, c%d, %d'%('mrc' if h>>4&1 else 'mcr',h>>5&7,R[t],n,m,g>>5&7)
    return '?%04x%04x'%(h,g)
