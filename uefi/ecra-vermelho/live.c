typedef unsigned int u32; typedef unsigned short u16; typedef unsigned long up;
#define W 1080u
#define S 5u
#define FBPA 0x9D400000u
#define DATAPA 0x9E002000u
#define N 35u

#ifdef HOST
extern u32 *hpde,*hpte; extern volatile u32* hva(u32); extern u32 hsp;
#define PDE hpde
#define PTE hpte
#define VA(x) hva(x)
#define CL(a)
#define CLI(a)
#define SYNC()
#define TLBI()
static u32 bad(u32 a){return a<0x80000000u;}
static u32 badw(void){return 0;}
#define SPV hsp
#define PCV 0x81400000u
#else
#define PDE ((volatile u32*)0xC0300000u)
#define PTE ((volatile u32*)0xC0000000u)
#define VA(x) ((volatile u32*)(x))
#define CL(a) __asm__ volatile("mcr p15,0,%0,c7,c10,1"::"r"(a):"memory")
#define CLI(a) __asm__ volatile("mcr p15,0,%0,c7,c14,1"::"r"(a):"memory")
#define SYNC() __asm__ volatile("dsb sy":::"memory")
#define TLBI() __asm__ volatile("dsb sy\n mcr p15,0,%0,c8,c7,0\n dsb sy\n isb"::"r"(0):"memory")
static __attribute__((noinline)) u32 bad(u32 a){ u32 r; if(a<0x80000000u) return 1;
 __asm__ volatile("mcr p15,0,%1,c7,c8,0\n isb\n mrc p15,0,%0,c7,c4,0":"=r"(r):"r"(a)); return r&1;}
static u32 badw(void){ u32 r; __asm__ volatile("mcr p15,0,%1,c7,c8,1\n isb\n mrc p15,0,%0,c7,c4,0":"=r"(r):"r"(0xC0300800u)); return r&1;}
#define SPV ((u32)__builtin_frame_address(0))
static inline u32 pcv(void){u32 r;__asm__("mov %0, pc":"=r"(r));return r;}
#define PCV pcv()
#endif
static __attribute__((noinline)) void hex(volatile u32*fb,const volatile u16*font,u32 col,u32 v,u32 n){
 while(n--){ u32 bits=font[(v>>(4*n))&15];
  for(u32 r=0;r<5*S;r++) for(u32 c=0;c<3*S;c++)
   if((bits>>(14-((r/S)*3+c/S)))&1) fb[(r+2)*W+16+col*4*S+c]=0xFFFFFFFFu;
  col++; }
}
/* tabela livre para emprestar, ou 0 */
static __attribute__((noinline)) u32 win(void){ u32 i;
 if(badw()) return 0;
 for(i=0x200;i<0x400;i++){ if(i==0x300||i==(PCV>>22)||i==(SPV>>22)) continue; if((PDE[i]&0x612)==0x12) return i; }
 return 0; }
/* troca as n primeiras entradas com v */
static __attribute__((noinline)) void swp(u32 i,u32*v,u32 n){ volatile u32*pt=PTE+i*1024u;
 for(u32 k=0;k<n;k++){ u32 o=pt[k]; pt[k]=v[k]; v[k]=o; CL(pt+k); }
 TLBI(); }
/* id!=0: a passa a ser o contador da linha */
static __attribute__((noinline)) void row(const volatile u16*font,u32 idx,u32 label,u32 a,u32 b,u32 c,u32 bg){
 u32 save[N],i=win(),pa=FBPA+(520u+idx*32u)*W*4u;
 if(!i) return;
 for(u32 k=0;k<N;k++) save[k]=((pa&~0xFFFu)+k*4096u)|0x93u;
 swp(i,save,N);
 { volatile u32*fb=VA((i<<22)+(pa&0xFFFu));
   {
   for(u32 r=0;r<30;r++) for(u32 x=0;x<620;x++) fb[r*W+x]=bg;
   hex(fb,font,0,label,1); hex(fb,font,2,a,8); hex(fb,font,11,b,8); hex(fb,font,20,c,8);
   for(u32 r=0;r<30;r++) for(u32 x=0;x<640;x+=8) CLI(&fb[r*W+x]);
  } SYNC(); }
 swp(i,save,N);
}

/* cartao: confirma a energia e mostra o estado do controlador. PRRR diz que indice de memoria e "dispositivo" */
static __attribute__((noinline)) void sd(void){
 u32 n,i,sv[2],st,ctl; volatile u32*v,*d;
#ifdef HOST
 n=1;
#else
 { u32 q; __asm__ volatile("mrc p15,0,%0,c1,c0,0":"=r"(q)); if(!((q>>28)&1)) return;
   __asm__ volatile("mrc p15,0,%0,c10,c2,0":"=r"(q)); for(n=0;((q>>(2*n))&3)>1;n++) if(n==5) return; }
#endif
 i=win(); if(!i) return;
 sv[0]=0x0C084000u|0x93u|((n&1)<<2)|((n&2)<<2)|((n&4)<<4); sv[1]=DATAPA|0x93u; swp(i,sv,2);
 v=VA(i<<22); d=VA((i<<22)+0x1100u);
 st=v[0x240/4]&15; (void)d;
 if(st){ ctl=((st&3)?1:0)|((st&12)?4:0); v[0x248/4]=st; SYNC(); v[0x24C/4]=ctl; SYNC(); }
 SYNC();
 swp(i,sv,2);
}

/* ---- lista de processos e de linhas de execucao ---- */
#define KB(font) (((const volatile u32*)(font))[24])
#define R32(a) (*VA(a))
#define T 3u
typedef unsigned char u8;
typedef struct { const volatile u16*font; u32 y,n; u8 s[96]; } L;
static __attribute__((noinline)) void puth(L*l,u32 v,u32 n){ while(n--) l->s[l->n++]=(v>>(4*n))&15; }
static __attribute__((noinline)) void putc_(L*l,u32 c){
 u32 k=99; if(c>='A'&&c<='Z') c+=32;
 if(c>='0'&&c<='9') k=c-'0'; else if(c>='a'&&c<='z') k=c-'a'+10; else if(c=='.') k=36;
 l->s[l->n++]=k; }
/* escreve a linha e limpa o resto; letras no fim do codigo */
static __attribute__((noinline)) void flush(L*l,u32 bg){
 static const u16 let[]={ 0x796F,0x5BED,0x7497,0x126F,0x5BAD,0x4927,0x5FED,0x6B6D,0x2B6A,0x7BE4,0x7B79,0x6BAD,0x388E,0x7492,0x5B6F,0x5B6A,0x5BFD,0x5AAD,0x5A92,0x72A7,0x0002 };
 u32 save[22],i=win(),k,pa=FBPA+l->y*W*4u; volatile u32*fb;
 l->y+=18; k=l->n; l->n=0; for(;k<88;k++) l->s[k]=99;
 if(!i) return;
 for(k=0;k<22;k++) save[k]=((pa&~0xFFFu)+k*4096u)|0x93u;
 swp(i,save,22);
 fb=VA((i<<22)+(pa&0xFFFu));
 for(u32 r=0;r<18;r++) for(u32 x=0;x<1056;x++){
  u32 g=l->s[x/12],c=(x%12)/T,on=0;
  if(g<37&&c<3&&r<15) on=((g<16?l->font[g]:let[g-16])>>(14-((r/T)*3+c)))&1;
  fb[r*W+x+12]=on?0xFFFFFFFFu:bg; }
 for(u32 r=0;r<18;r++) for(u32 x=0;x<1080;x+=8) CLI(&fb[r*W+x]);
 SYNC();
 swp(i,save,22);
 for(k=0;k<88;k++) l->s[k]=99;
}
static __attribute__((noinline)) u32 badu(u32 a){
#ifdef HOST
 return a<0x1000;
#else
 u32 r; __asm__ volatile("mcr p15,0,%1,c7,c8,0\n isb\n mrc p15,0,%0,c7,c4,0":"=r"(r):"r"(a)); return r&1;
#endif
}
/* escreve modulo+deslocamento; h e o inicio da lista de modulos do processo */
static __attribute__((noinline)) u32 mod(L*l,u32 h,u32 a){
 u32 e=h,m,i;
 for(i=0;i<200;i++){ if(badu(e)) return 0; e=R32(e); if(e==h||badu(e)||badu(e+0x30)) return 0;
  m=R32(e+0x18); if(a-m<R32(e+0x20)) break; }
 if(i==200) return 0;
 h=R32(e+0x30);
 if(!badu(h)) for(i=0;i<8;i++) putc_(l,((const volatile u16*)VA(h))[i]);
 puth(l,a-m,6); l->n++; return 1; }
/* o mesmo, mas so se v for o regresso de uma chamada */
static __attribute__((noinline)) void code(L*l,u32 h,u32 v){
 u32 a=v-1,x;
 if(!(v&1)||a<0x10000||a>=0x80000000u||badu(a-4)||badu(a)) return;
 x=*(const volatile u16*)VA(a-2);
 if((x&0xFF87)!=0x4780&&!((x&0xD000)==0xD000&&(*(const volatile u16*)VA(a-4)&0xF800)==0xF000)) return;
 mod(l,h,a); }
__attribute__((used)) void trace(const volatile u16*font,u32 id,const volatile u32*r){ (void)font;(void)id;(void)r; sd(); }
static __attribute__((noinline)) void pname(L*l,u32 p){
 if(bad(p+0x16C)||bad(p+0x280)) return;
 for(u32 v=0;v<15;v++){ u32 c=((const volatile u8*)VA(p+0x16C))[v]; if(!c) break; putc_(l,c); }
 l->n++; puth(l,R32(p+0xB0),4); l->n++; puth(l,R32(p+0x280),8); l->n+=2; }
static __attribute__((noinline)) void utext(L*l,u32 v,u32 k){
 if(k>264) k=264;
 while(k){ for(l->n=0;l->n<88;l->n++) l->s[l->n]=99; for(l->n=0;l->n<88&&k;k--,v+=2){ if(badu(v)) k=1; else putc_(l,*(const volatile u16*)VA(v)); } flush(l,0xFF602000u); } }
/* r: r0-r3,r12,lr e a seguir a pilha de quem chamou */
__attribute__((used)) void bug(const volatile u16*font,const volatile u32*r){
 u32 t=r[7],f[9],n=0,sp=(u32)(up)(r+8);
 row(font,9,11,r[0],r[1],r[2],0xFFA00000u);
 row(font,10,12,r[3],r[6],r[5],0xFFA00000u);
 if((t&3)==0&&!bad(t)&&!bad(t+0x84)) row(font,11,13,VA(t)[0x80/4],VA(t)[0x78/4],VA(t)[0x74/4],0xFFA00000u);
 for(u32 i=0;i<9;i++) f[i]=0;
 for(u32 i=0;i<1024&&n<9;i++){ u32 v; if(((sp&0xFFF)==0||i==0)&&bad(sp)) break; v=*VA(sp); sp+=4; if((v&1)&&v>=0x81000000u&&v<0x82000000u) f[n++]=v; }
 for(u32 i=0;i<3;i++) row(font,12+i,14,f[3*i],f[3*i+1],f[3*i+2],0xFF602000u);
 { L l; u32 c,p,k,v; l.font=font; l.y=1040; for(l.n=0;l.n<88;l.n++) l.s[l.n]=99; l.n=0;
  if((r[0]&~0x10000000u)==0xEFu) pname(&l,r[1]);
#ifdef HOST
  c=0x88000000u+0x100;
#else
  __asm__("mrc p15,0,%0,c13,c0,3":"=r"(c)); c&=~63u;
#endif
  if(!bad(c+0x74)){ p=R32(c+0x74); pname(&l,p); flush(&l,0xFFA00000u);
   if(!bad(p+0x140)&&!badu(v=R32(p+0x140)+0x10)&&!badu(v=R32(v)+0x44)) utext(&l,R32(v),(R32(v-4)&0xFFFFu)/2);
   /* UIX: descritores {texto,tamanho} depois da marca AABBCCDE, algures na pilha do utilizador */
#ifdef HOST
   c=0x89E00000u;
#else
   __asm__("mrc p15,0,%0,c13,c0,2":"=r"(c));
#endif
   if(!badu(c+8)){ k=R32(c+4); for(v=R32(c+8)&~3u;v<k;v+=4){
     if(!(v&0xFFF)&&badu(v)){ v+=0xFFC; continue; }
     if(R32(v)==0xAABBCCDEu&&!badu(v+0x50)&&R32(v+0x1C)==1){ for(t=0x20;t<=0x50;t+=8) if(R32(v+t)&&R32(v+t+4)<4096) utext(&l,R32(v+t),R32(v+t+4)); break; } } }
   /* registo da excecao: codigo de saida, 0, 0, endereco, n, tipo, alvo */
   if(!badu(c+8)&&!bad(p+0x280)&&!badu(v=R32(p+0x140)+0xC)){ u32 h=R32(v)+0xC,e=R32(p+0x280); k=R32(c+4);
    for(v=R32(c+8)&~3u;v<k;v+=4){
     if(!(v&0xFFF)&&badu(v)){ v+=0xFFC; continue; }
     if(R32(v)==e&&(e>>30)==3&&!badu(v+0x18)&&R32(v+8)==0&&R32(v+0x10)<4){
      puth(&l,R32(v+0xC),8); l.n++; mod(&l,h,R32(v+0xC)&~1u); puth(&l,R32(v+0x14),1); l.n++; puth(&l,R32(v+0x18),8); flush(&l,0xFFA00000u);
      for(v-=0x1B0;v<k&&l.y<2230;v+=4){ if(!(v&0xFFF)&&badu(v)) break; code(&l,h,R32(v)); if(l.n>70) flush(&l,0xFF000000u); }
      flush(&l,0xFF000000u); break; } } }
  }
 }
#ifndef HOST
 for(;;) __asm__ volatile("wfi");
#endif
}
