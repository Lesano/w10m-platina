#define HOST
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
unsigned *hpde,*hpte,hsp=0x9b000000;
#include "live.c"
static u32 sdr[1024];
static unsigned char *phys(u32 pa){ static unsigned char*fb,*dt; if(!fb){fb=mmap(0,0xB00000,3,0x22,-1,0);dt=mmap(0,0x10000,3,0x22,-1,0);}
 if(pa>=0x0C084000&&pa<0x0C085000)return (unsigned char*)sdr+(pa-0x0C084000); if(pa>=0x9D400000&&pa<0x9DF00000)return fb+(pa-0x9D400000); if(pa>=0x9E000000&&pa<0x9E010000)return dt+(pa-0x9E000000); printf("PA mau %x\n",pa);abort();}
volatile u32* hva(u32 v){ if((v>>22)==0x210) return (volatile u32*)(phys(hpte[v>>12]&~0xFFF)+(v&0xFFF)); return (volatile u32*)(unsigned long)v; }
#define M(a) (*(u32*)(unsigned long)(a))
#define KBASE 0x8145D000u
static u32 heap=0x88010000;
static void hmod(u32 head,u32 base,u32 size,const char*n){ u32 e=heap;heap+=0x100; M(e+0x18)=base;M(e+0x20)=size;M(e+0x30)=e+0x80; for(int i=0;n[i];i++)*(u16*)(unsigned long)(e+0x80+2*i)=n[i]; u32 last=M(head+4); M(e)=head;M(e+4)=last;M(last)=e;M(head+4)=e; }
static u32 proc(u32 head,const char*n,u32 pid,int nt){ u32 p=heap;heap+=0x800; strcpy((char*)(unsigned long)(p+0x16C),n);M(p+0xB0)=pid;M(p+0x280)=0x103;u32 l=p+0xB4,last=M(head+4);M(l)=head;M(l+4)=last;M(last)=l;M(head+4)=l;
 u32 h=p+0x190;M(h)=h;M(h+4)=h; for(int i=0;i<nt;i++){u32 t=heap;heap+=0x800;u32 k=heap;heap=(heap+0x3000)&~0xFFFu;M(t+0x370)=pid+4*i+4;M(t+0x40)=k+0x10;
  M(k+0x20)=KBASE+0x23199;M(k+0x40)=KBASE+0x2CE001;M(k+0x44)=KBASE+0x2CE011;M(k+0x60)=0x87CB0000+0xE495;M(k+0x70)=0xdead;
  u32 q=t+0x3A4,z=M(h+4);M(q)=h;M(q+4)=z;M(z)=q;M(h+4)=q;} return p;}
static void call(u32 a){ *(u16*)(unsigned long)(a-4)=0xF000;*(u16*)(unsigned long)(a-2)=0xF801; }
int main(){ if(mmap((void*)0x80000000UL,0x20000000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED|MAP_NORESERVE,-1,0)==MAP_FAILED)return 1;
 hpte=mmap(0,1<<22,3,0x22,-1,0);hpde=hpte+(0xC0300000-0xC0000000)/4; hpde[0x210]=0x82000013;for(int i=0;i<1024;i++)hpte[0x210*1024+i]=0x5550000+i;
 for(int i=0x200;i<0x400;i++)if(i!=0x210)hpde[i]=0;
 static u16 f[64]={0x7B6F,0x2C97,0x73E7,0x73CF,0x5BC9,0x79CF,0x79EF,0x7249,0x7BEF,0x7BCF,0x7BED,0x6BAE,0x7927,0x6B6E,0x79E7,0x79E4};
 *(u32*)&f[48]=KBASE; u32 mh=KBASE+0x1EBC78,ph=KBASE+0x1F0000; M(mh)=M(mh+4)=mh;M(ph)=M(ph+4)=ph;
 hmod(mh,KBASE,0x580000,"ntoskrnl.exe");hmod(mh,0x87CB0000,0x100000,"NTFS.sys");
 call(KBASE+0x2CE010);call(KBASE+0x23198);call(0x87CBE494);
 u32 s=proc(ph,"System",4,20);M(KBASE+0x24D598)=s;proc(ph,"smss.exe",0xF4,3);proc(ph,"csrss.exe",0x120,8);proc(ph,"wininit.exe",0x140,2);proc(ph,"services.exe",0x150,6);proc(ph,"TaskHostW-zq.exe",0x250,30);
 u32 d=proc(ph,"svchost.exe",0x1C0,3); M(d+0x280)=0xC0000005; M(0x88000100+0x74)=d; u32 peb=0x89F00000,pp=0x89F01000,cs=0x89F02000; M(d+0x140)=peb;M(peb+0x10)=pp; const char*cl="C:\\Windows\\system32\\svchost.exe -k LocalSystemNetworkRestricted -p -s AccountProvSvc"; int n=strlen(cl); M(pp+0x40)=2*n|(2*n+2)<<16; M(pp+0x44)=cs; for(int i=0;i<n;i++)*(u16*)(unsigned long)(cs+2*i)=cl[i];
 u32 teb=0x89E00000,st=0x89E10000; M(teb+4)=st+0x8000;M(teb+8)=st; u32 zs=st+0x4000; M(zs)=0xAABBCCDE;M(zs+0x1C)=1;
 const char*zt[]={"dwm.exe","12345678","res://UIXMobileAssets1080x1920!x.uix",0,"12,34","error : Could not load resource abc","UI Thread Hang Detected"}; for(int k=0;k<7;k++) if(zt[k]){ u32 q=0x89E20000+k*0x400; int n=strlen(zt[k]); for(int i=0;i<n;i++)*(u16*)(unsigned long)(q+2*i)=zt[k][i]; M(zs+0x20+8*k)=q;M(zs+0x24+8*k)=n+1;}
 mmap((void*)0x70000000UL,0x1000000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED|MAP_NORESERVE,-1,0);
 {u32 ld=0x89F03000; M(peb+0xC)=ld; M(ld+0xC)=M(ld+0x10)=ld+0xC; hmod(ld+0xC,0x70100000,0x190000,"UIXMobile.dll"); hmod(ld+0xC,0x70300000,0x100000,"d2d1.dll"); hmod(ld+0xC,0x70500000,0x100000,"ntdll.dll");
  M(zs)=0; u32 er=st+0x5000; M(er)=0xC0000005;M(er+12)=0x70301234;M(er+16)=2;M(er+20)=1;M(er+24)=0x18;
  call(0x70301100);M(er-0x1A0+0x3C)=0x70301101; for(int i=0;i<30;i++){u32 a=(i&1?0x70100000:0x70500000)+0x2000+0x100*i;call(a);M(er+0x80+i*20)=a+1;} M(er+0x90)=0x70301135; }
 sdr[0x90]=3; trace(f,8,0); static u32 r[64]; u32*rr=(u32*)0x88000800UL; rr[0]=0xEF;rr[1]=d;rr[2]=0;rr[3]=0;rr[5]=KBASE+0xCEB61;rr[6]=0;rr[7]=0;rr[9]=KBASE+0x3F572B; hsp=0x9b000000; bug(f,rr);
 {FILE*o=fopen("q.raw","wb");fwrite(phys(0x9D400000)+1080*4*760,4,1080*1500,o);fclose(o);}
 int bad=0;for(int i=0;i<1024;i++)if(hpte[0x210*1024+i]!=0x5550000+i)bad++;printf("ptes nao repostos: %d clear %x ctl %x\n",bad,sdr[0x92],sdr[0x93]);}
