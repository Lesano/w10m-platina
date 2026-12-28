int main(){static PL_EXT d;G=&d;d.display_on=1;d.keys_on=7;for(int i=0;i<512;i++)core[512+i]=0xFFF00;core[512+37]=8<<8;core[512+211]=0x2C6<<8;
 pl_thread(&d);printf("fim: erros %u res %d scl %d keys %x\n",d.errors,res,cl,d.keys);
 /* sem PMIC: nada de botoes, sem falhas */
 for(int i=0;i<512;i++)core[512+i]=0xFFF00;d.pon=d.gpio7=0;keys_start(&d);d.keys=d.keys_raw=0;keys_poll(&d);keys_poll(&d);printf("sem canais: keys %x\n",d.keys);}
