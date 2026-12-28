
#include <stdio.h>
#include <string.h>
#include <stdint.h>
typedef uint32_t ULONG;typedef uint16_t USHORT;typedef uint8_t UCHAR,BOOLEAN;typedef int64_t LONGLONG;typedef void*PVOID;typedef unsigned short WCHAR;
#define OP3_SUBPIXEL_SCALE 4U
#define MAX_FINGERS        10U
#define QUEUE_SLOTS        32U
#define PENDING_IRP_SLOTS  8U
#define REPORT_BYTES       10U
#define IO_MOUSE_INCREMENT 6

/* o ecra do Windows e 1080x2280 inteiro; o toque cobre as 2280 linhas */
#define WIN_TOP            0U
#define WIN_HEIGHT         2280U

#define TLMM_PHYS(n)       (0x03900000ULL + 0x1000ULL * (n))
#define PIN_SDA            0
#define PIN_SCL            1
#define PIN_RST            2
#define PIN_IRQ            3
#define PINS               4
#define CFG_FREE           3U          /* entrada, pull-up */
#define CFG_LOW            0x203U      /* saida, valor 0 */

typedef struct { BOOLEAN down; USHORT x, y; } FINGER;
typedef struct{ULONG pin[4][2];volatile BOOLEAN stop_flag;FINGER prev[10];USHORT last_scan;ULONG scan_tick,frames,errors,resets;volatile ULONG*pon,*gpio7;UCHAR keys,keys_raw,keys_seen,keys_on;volatile UCHAR display_on;PVOID display_cb;}PL_EXT;
typedef struct{int a;}GUID;typedef int NTSTATUS;
#define STATUS_SUCCESS 0
#define PAGE_READWRITE_NOCACHE 0
#define KEY_POWER 1U
#define KEY_UP 2U
#define KEY_DOWN 4U
#define PPID_PON 8U
#define PPID_GPIO7 0x2C6U
#define SPMI_CORE 0x0800F000ULL
#define SPMI_OBS(apid) (0x09400000ULL+0x8000ULL*(apid))
static ULONG core[1024],pch[1024],gch[1024];static ULONG sc_of(void);
static volatile void*MmMapIoSpaceEx(uint64_t a,ULONG n,int f){(void)n;(void)f;if(a==SPMI_CORE)return core;if(a==SPMI_OBS(37))return pch;if(a==SPMI_OBS(211))return gch;printf("MAPA ERRADO %llx\n",(unsigned long long)a);return 0;}
#define MmUnmapIoSpace(a,b) ((void)0)

#define mem_zero(p,n) memset(p,0,n)
#define mem_copy memcpy
#define reg_log_dword(n,v) printf("reg %s = %x\n",#n,(unsigned)(v))
#define reg_log_value(n,t,p,l) do{printf("reg bin:");for(int _i=0;_i<(int)(l);_i++)printf(" %02x",((UCHAR*)(p))[_i]);puts("");}while(0)
#define KeGetCurrentThread() 0
#define KeSetPriorityThread(a,b) 0
static ULONG tick;static int cl=1,da=1,drive0;static PL_EXT*G;static int res;static ULONG fr,bytes;
static int ExSetTimerResolution(ULONG a,int b){res+=b?1:-1;return 0;}
/* cena: lista de (id,x,y) por fotograma */
typedef struct{int n;int f[3][3];}SC;
static SC sc[]={{0},{0},{1,{{1,540,1000}}},{1,{{1,544,1004}}},{2,{{1,548,1008},{2,100,300}}},{1,{{2,100,310}}},{0},{0},{1,{{1,300,50}}},{1,{{1,300,100}}},{1,{{1,300,130}}},{1,{{1,300,60}}},{0},{0},{1,{{1,10,2200}}},{0},{0}};
static ULONG sci;
static int KeDelayExecutionThread(int a,int b,LONGLONG*t){tick+=(ULONG)(-*t*192/100);if(-*t<=300000){fr++;sci=fr/3;if(fr>450)G->stop_flag=1;}return 0;}
static int st,bitn,sh,addr,rw,first,ackp,pda=1,pcl=1,reg,txb,active,resets,wc;static UCHAR pg[3],wb[8];
static int sda(void){return da&&!drive0;}
static UCHAR rd(int r){bytes++;
 if(pg[0]==1&&pg[1]==0xF6){UCHAR t[6]={0x0A,0,0,0x72,0x66,3};return r>=0x4E&&r<0x54?t[r-0x4E]:0;}
 if(pg[0]==2&&pg[1]==0x1C){if(r==0x60)return resets>=2?0xA0:0;if(r>=0x78){UCHAR t[15]={0x15,0xEA,18,36,4,0x38,8,0xE8,14,10,0,1,1,1,8};return r-0x78<15?t[r-0x78]:0;}
  if(sci<sizeof sc/sizeof*sc){SC*s=&sc[sci];int k=r/6;
   if(sci==5){ if(k==0)return 0xFF; k--; } /* buraco na 1a posicao */
   if(k<s->n){int*f=s->f[k];UCHAR t[6]={(UCHAR)(f[0]<<3|2),f[1]>>4,f[2]>>4,(UCHAR)((f[1]&15)<<4|(f[2]&15)),9,9};return t[r%6];}}return 0xFF;}
 return 0;}
static void step(void){int d=sda(),c=cl;
 if(c&&pcl&&pda&&!d&&!drive0){active=1;bitn=0;sh=0;first=1;ackp=0;rw=0;wc=0;st=0;}
 else if(c&&pcl&&!pda&&d){if(active&&!rw&&wc){if(addr==0x62&&wb[0]==0&&wb[1]==0x69)resets++;if(addr==1&&wb[0]==0xFF&&wc==3){pg[0]=wb[1];pg[1]=wb[2];}}active=0;drive0=0;}
 else if(active&&c&&!pcl){if(st==0){if(bitn<8){sh=sh<<1|d;bitn++;}}else if(st==1&&bitn==8&&d)st=2;}
 else if(active&&!c&&pcl){
  if(st==0){if(bitn==8&&!ackp){int ok=1;if(first){addr=(sh>>1)&127;rw=sh&1;ok=addr==1||addr==0x62;}else{wb[wc<8?wc:7]=sh;if(!wc)reg=sh&255;wc++;}if(ok){drive0=1;ackp=1;}else active=0;}
   else if(ackp){drive0=0;ackp=0;bitn=0;sh=0;if(first&&rw){st=1;txb=rd(reg++);bitn=0;drive0=!(txb>>7&1);}first=0;}}
  else if(st==1){bitn++;if(bitn<8)drive0=!(txb>>(7-bitn)&1);else if(bitn==8)drive0=0;else{txb=rd(reg++);bitn=0;drive0=!(txb>>7&1);}}
  else drive0=0;}
 pda=sda();pcl=cl;}
static BOOLEAN pl_push_reports(PL_EXT*d,const UCHAR r[][10],ULONG n){(void)d;if(r[0][0]==3){printf("cena %u: BOTOES %x\n",sci,r[0][1]);return 1;}printf("cena %u:",sci);for(ULONG i=0;i<n;i++)printf(" [%s id%u x%u y%u t%u n%u]",r[i][1]?"BAIXO":"LARGA",r[i][2],(r[i][3]|r[i][4]<<8)/4,(r[i][5]|r[i][6]<<8)/4,r[i][7]|r[i][8]<<8,r[i][9]);puts("");return 1;}
/* ---- I2C ---- */
static int bounce;
static void pmic(ULONG*c,int g){ULONG a=(c[0]>>4)&255,v=0;if(!(c[0]>>27==1))puts("COMANDO ERRADO");
 if(!g){if(a==4)v=0x0b;if(a==0x10){if(sci>=20&&sci<24)v=1;if(sci>=30&&sci<33)v|=2;if(sci==60&&bounce++==0)v|=1;if(sci>=80&&sci<84)v|=1;}}
 else{if(a==0x46)v=0x80;if(a==8)v=(sci>=40&&sci<44)?0x80:0x81;}
 c[2]=1;c[6]=v;}
static ULONG ticks(void){tick+=4;if(pch[0]){pmic(pch,0);pch[0]=0;}if(gch[0]){pmic(gch,1);gch[0]=0;}if(G)G->display_on=!(sci>=50&&sci<82);return tick;}

static void half_bit(void) {
    ULONG t = ticks();
    while (ticks() - t < 14U) { }
}

static void line(PL_EXT*d,ULONG p,BOOLEAN h){d->pin[p][0]=h?CFG_FREE:CFG_LOW;tick+=3;if(p)cl=h;else da=h;step();}

static BOOLEAN level(PL_EXT*d,ULONG p){tick+=3;return p?cl:sda();}

