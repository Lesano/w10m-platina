# Notas técnicas

Estado em 2026-12-28. "Confirmado" quer dizer visto no telemóvel.

## Aparelho e arranque
- O ABL arranca uma imagem AArch32 em 0x80008000 (SVC, MMU e caches desligadas). MIDR 51AF8014, MPIDR 80000000, temporizador 19,2 MHz.
- `Shim/shim.S` copia o UEFI para 0x80200000 e o ramdisk (48 MiB, `disk-upd.img`) para 0xA0000000. O ramdisk não pode passar de 48 MB.
- Framebuffer 0x9D400000, 1080x2280, 32 bpp, 4320 bytes por linha. O GOP do Windows é 1080x1920 com base 0x9D487000: 128 linhas pretas em cima e 232 em baixo.
- 0x9D400000 a 0x9F800000 está mapeado sem cache no UEFI. 0x9E000000 (consola), 0x9E000010 (endereço do ramdisk) e 0x9E002000 (ecrã vermelho) estão em uso.
- RAM dada ao Windows: 0x80000000-0x85600000, 0x95400000-0x9D400000, 0xA3000000-0xB0000000, 0xB0400000-0xE0000000.
- Dispositivos: GCC 0x00100000, TLMM norte 0x03900000, SPMI 0x0800F000, SPMI leitura 0x09400000, microSD (SDC2) 0x0C084000, GICv3 0x17A00000 (redistribuidores 0x17B00000), WDT 0x17817000, PS_HOLD 0x010AC000.

## PSCI / núcleos (bloqueado)
- O DTB declara `arm,psci-1.0` por `smc` para os 8 núcleos (MPIDR 0-3 e 0x100-0x103).
- Confirmado: no UEFI (Thumb, MMU ligada) o `PSCI_VERSION` (0x84000000) não volta.
- `testes/psci.py` repete o pedido em modo ARM, logo à entrada e sem UEFI: teste1 = SMC, teste2 = HVC, teste3 = SMC SIP 0x02000601 primeiro. O Lesano disse que nenhum funcionou. Não ficou registado em que linha parou cada um.
- Hipótese por provar: o EL2/EL3 da Xiaomi não trata chamadas vindas de EL1 em AArch32.
- Ideias: ver o `hyp`, `tz` e `abl` deste firmware; acordar os núcleos a partir de um arranque de 64 bits e passá-los a 32.
- Por isso o MADT tem 1 núcleo e o FADT não anuncia PSCI. O reinício por PSCI também não funciona.

## Kernel do Elite x3
- EPROCESS: Pid +0xB0, ActiveProcessLinks +0xB4, Peb +0x140, ImageFileName +0x16C, ExitStatus +0x280. ETHREAD: KernelStack +0x40, processo +0x74 e +0x150, Tid +0x370.
- O bugcheck é desviado para o ecrã vermelho, que mostra o módulo e o deslocamento da exceção e as chamadas da pilha.
- Verificação de assinaturas: RVA 0x405C14, `mov r2,r6; mov r0,r5` passa a `mov r2,r6; movs r0,#0`. Feito no ExitBootServices (`CI-INICIO`/`CI-FIM` no `PlatinaBoot.c`).
- Os `.uix` são carregados como imagem e verificados. As DLL 1080x1920 só têm assinatura em `.cat`, instalados em CatRoot. Sem eles, o DWM cai com E0554958.

## Escala
- O ShellChrome (RVA 0xEB146) exige que a escala do UIX seja igual à de `GetScaleFactorForMonitor`. Se não for, o DWM cai com C0000005.
- Fórmula do dxgkrnl: `dpi = px*254/(mm*10)`, `v = dpi*180*100/26880`. Limiares 120, 139, 163, 178, 213, 232, 275, 325, 375, 425, 450 dão 100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500%.
- É preciso um EDID (senão fica 100%) e uma área de pelo menos 16000 mm2. Solução: `EDID_OVERRIDE` de 120x213 mm em `Enum\DISPLAY\<mon>\<inst>\Device Parameters`, mais `Services\PhysicalDisplaySizeOverride` 68x121 (250%) ou 64x114 (300%).
- `UIX\PixelsPerViewPixelOverride` tem de estar ausente.

## Toque (Novatek NT36672)
- I2C feito à mão: GPIO 14 SDA, 15 SCL, 66 reset, 67 aviso. Registos em 0x03900000+0x1000*n (ctl +0, io +4).
- Endereços 0x62 (hardware) e 0x01 (firmware). O chip responde `0A 00 00 72 66 03`; os eventos estão na página 0x21C00.
- 6 bytes por dedo: id = b0>>3, estado = b0&7 (1 ou 2 = em baixo), x = b1<<4|b3>>4, y = b2<<4|b3&15.
- `pltouch.sys` é um minidriver HID para ACPI\PLAT0001 (dispositivo TCHP na DSDT). Coordenadas x4, com y-128.

## Botões
- Ligar e volume menos: PM660 (SID 0), PON 0x800, registo 0x810 bit 0 e bit 1. Volume mais: PM660L (SID 2) GPIO 7, 0xC608 bit 0, ativo a 0.
- Coleção HID Generic Desktop/0x0D, relatório 3: usages 01:81 (ligar), 0C:E9 (volume mais), 0C:EA (volume menos). O `buttonconverter.sys` do Windows faz o resto.
- O driver escreve diagnóstico em `Services\pltouch\Parameters` (Stage, InitRc, PonInfo, Gpio7Info, KeysSeen, Display). O `instalar-toque.ps1` mostra-o quando se corre com o cartão no PC.

## Ecrã inteiro 1080x2280
- Confirmado: GOP a 1080x2280, base 0x9D400000, no `FbGopDxe.c`. O Windows arranca até ao Welcome sem a faixa preta de cima, com a escala a 250%.
- Falta: fica uma faixa preta em baixo. O `uixmobile.dll` só desenha 1920 linhas.
- O `ShellChrome.dll` escolhe sozinho os recursos 1080x1920 para um ecrã de 2280. Não é preciso mexer.
- O `uixmobile.dll` tem uma tabela fixa de resoluções (480x800 a 1440x2560, sem 2280) e lê `ResolutionOverrideHeight` em `HKLM\Software\Microsoft\UIX`. Com 1920 ele escolhe os recursos 1080x1920 (senão caía nos 480x800), **mas usa o mesmo valor para a altura da área de desenho**: daí a faixa. O `ajustar-escala.ps1 -Altura 2280` põe este valor.
- Falhou: alterar 2 bytes do `uixmobile.dll` (tabela 1920->2280) para ele desenhar 2280. Parte a assinatura `.cat` da Microsoft; o `sihost.exe` recusa-se a carregar a interface e dá ecrã vermelho com `80270234` (facility SHELL), origem no `Windows.Shell.ServiceHostBuilder.dll`. A verificação das DLL de utilizador (UMCI) é separada da dos drivers (que desligamos no `PlatinaBoot.c`), por isso o truque do kernel não ajuda aqui. O `ajustar-escala.ps1` só repõe a DLL original se a encontrar alterada.
- EDID/tamanho para 2280: 120x253 mm no EDID, 68x144 mm no `PhysicalDisplaySizeOverride` dá 250% (64x135 dá 300%). Relógio do EDID 167,04 MHz, limite subido de 150 para 170.
- Ideias por tentar para tirar a faixa: política de integridade (SiPolicy/TestSigning) que aceite a DLL alterada; ou descobrir outro valor que separe a área de desenho da escolha de recursos.

## Toque no ecrã inteiro
- Confirmado: `WIN_TOP` 0, `WIN_HEIGHT` 2280, descritor HID com Y máximo 9119 (`pltouch.c` e `simulacao/chip.inc`). O toque acerta em todo o ecrã, incluindo o botão Next do OOBE.
- Cuidado: o ecrã do Windows é 1080x2280 (vem do GOP), não 1920. Se o digitalizador disser 1920, o Windows estica o toque e o fundo do ecrã fica fora de alcance — foi o que fez parecer o sistema «preso na parte dos apps» (era o Next que não respondia, não falta de núcleos).

## Entalhe no ecrã inteiro (por fazer)
- O entalhe no topo e os cantos redondos tapam parte da imagem: talvez começar na linha 128 (1080x2152) fique melhor. A faixa preta de baixo (ver acima) continua por resolver.
