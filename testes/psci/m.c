typedef unsigned int u32; typedef unsigned short u16; typedef unsigned char u8;
#define W 1080u
#define H 2280u
#ifdef HOST
#include <stdio.h>
#include <stdlib.h>
static u32 fbm[W*H]; static volatile u32 mm[0x1000];
#define FB fbm
#define MEM(o) (&mm[(o)/4])
static u32 tk; static u32 now(void){return tk+=50;}
#define RD(n,s) (n)=0
static u32 smc_arm(u32 f,u32 a,u32 b,u32 c){ if(f==0x84000000)return 0x10000; if(f==0x8400000A)return 0; if(f==0x84000004)return 1;
 if(f==0x84000003){ volatile u32*s=&mm[(c-0x9F400000u)/4]; if(a==0x102)return -2; s[1]=0x80000000|a; s[6]=tk+4000; s[2]=0x51AF8014; s[3]=0x1D3; s[0]=0x4E55434C; return 0;} return -1;}
#define hvc_arm smc_arm
#define smc_thumb smc_arm
static u32 sec_entry[1];
#define sec_end sec_entry
#else
#define FB ((volatile u32*)0x9D400000u)
#define MEM(o) ((volatile u32*)(0x9F400000u+(o)))
u32 smc_arm(u32,u32,u32,u32),hvc_arm(u32,u32,u32,u32),smc_thumb(u32,u32,u32,u32);
extern u32 sec_entry[],sec_end[];
static u32 now(void){u32 a,b;__asm__ volatile("isb\n mrrc p15,1,%0,%1,c14":"=r"(a),"=r"(b));return a;}
#define RD(n,s) __asm__ volatile("mrc p15,0,%0," s:"=r"(n))
#endif
#if MODO==2
#define CALLX hvc_arm
#define TIT "teste 2  hvc"
#else
#define CALLX smc_arm
#define TIT (MODO==1?"teste 1  smc":"teste 3  sip")
#endif
static const u16 f[]={0x7B6F,0x2C97,0x73E7,0x73CF,0x5BC9,0x79CF,0x79EF,0x7249,0x7BEF,0x7BCF,0x7BED,0x6BAE,0x7927,0x6B6E,0x79E7,0x79E4,
 0x796F,0x5BED,0x7497,0x126F,0x5BAD,0x4927,0x5FED,0x6B6D,0x2B6A,0x7BE4,0x7B79,0x6BAD,0x388E,0x7492,0x5B6F,0x5B6A,0x5BFD,0x5AAD,0x5A92,0x72A7,0x0002};
#define S 6u
static u32 cx,cy;
static void ch(u32 c){ u32 k=99;
 if(c>='0'&&c<='9')k=c-'0'; else if(c>='a'&&c<='z')k=c-'a'+10; else if(c=='.')k=36;
 if(k<37) for(u32 r=0;r<5*S;r++) for(u32 x=0;x<3*S;x++) if((f[k]>>(14-((r/S)*3+x/S)))&1) FB[(cy+r)*W+cx+x]=0xFFFFFFFFu;
 cx+=4*S; }
static void t(const char*s){ while(*s) ch((u8)*s++); }
static void h(u32 v){ for(u32 n=8;n--;){u32 d=(v>>(4*n))&15; ch(d<10?'0'+d:'a'+d-10);} ch(' '); }
static void nl(void){ cx=48; cy+=7*S+4; }
static void bar(u32 c){ for(u32 i=2120*W;i<2200*W;i++) FB[i]=c; }
void fault(u32 n,u32 lr,u32 sp){ nl(); t("excecao "); h(n); h(lr); h(sp); bar(0xFFFF0000u);
#ifndef HOST
 for(;;)__asm__ volatile("wfe");
#endif
}
static u32 wait(volatile u32*s){ u32 a=now(); while(s&&s[0]!=0x4E55434Cu&&now()-a<19200000u){} if(!s) while(now()-a<192000u){} return s&&s[0]==0x4E55434Cu; }
int main(void){ u32 a,b,v,ok=1; static const u16 id[8]={0,1,2,3,0x100,0x101,0x102,0x103};
 for(u32 i=0;i<W*H;i++) FB[i]=0xFF000000u;
 cy=220; nl(); t(TIT); nl(); nl();
 RD(a,"c0,c0,5"); RD(b,"c0,c1,1"); t("nucleo "); h(a); h(b); nl();
#ifndef HOST
 __asm__ volatile("mrs %0,cpsr":"=r"(b));
#endif
 RD(v,"c1,c0,0"); t("estado "); h(b); h(v); nl(); nl();
#if MODO==3
 t("sip ... "); h(CALLX(0x02000601u,1,0x02000601u,0)); nl();
#endif
 t("versao ... "); v=CALLX(0x84000000u,0,0,0); h(v); nl();
 if((int)v<0){ t("sem psci"); bar(0xFFFFFF00u); return 0; }
 t("acordar ... "); h(CALLX(0x8400000Au,0x84000003u,0,0)); nl();
 t("reiniciar ... "); h(CALLX(0x8400000Au,0x84000009u,0,0)); nl(); nl();
 for(u32 i=0;i<(u32)(sec_end-sec_entry);i++) MEM(0)[i]=sec_entry[i];
 for(u32 k=0;k<8;k++){ volatile u32*s=MEM(0x1000u+0x40u*k); u32 on,st,e=0;
  if(id[k]==(a&0xFFFFu)) continue;
  for(u32 i=0;i<16;i++) s[i]=0;
#ifndef HOST
  __asm__ volatile("dsb sy\n isb":::"memory");
#endif
  ch('0'+(id[k]>>8)); ch('0'+(id[k]&15)); t("  "); st=now(); on=CALLX(0x84000003u,id[k],0x9F400000u,0x9F401000u+0x40u*k); h(on);
  if(!on&&wait(s)){ h(s[1]); h(s[3]); h((s[6]-st)/19u);
   for(u32 i=0;i<100;i++){ e=CALLX(0x84000004u,id[k],0,0); if(e==1) break; wait(0); }
   if(e==1){ t("ok"); ok++; } else t("nao dormiu"); }
  else t("sem resposta");
  nl(); }
 nl(); t("prontos "); ch('0'+ok); nl();
#if MODO!=2
 t("thumb ... "); h(smc_thumb(0x84000000u,0,0,0)); nl();
#endif
 bar(ok==8?0xFF00C000u:0xFFFFFF00u);
#ifdef HOST
 FILE*o=fopen("s.ppm","wb"); fprintf(o,"P6 %u %u 255\n",W,H); for(u32 i=0;i<W*H;i++){u32 p=fbm[i];fputc(p>>16,o);fputc(p>>8,o);fputc(p,o);} fclose(o);
#endif
 return 0; }
