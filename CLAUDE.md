# W10M no Mi 8 Lite (platina, SDM660)

Port do Windows 10 Mobile ARM32 (HP Elite x3, 14393.953) para o Xiaomi Mi 8 Lite, a partir do microSD.
Antes de mexer em kernel, UIX, toque, SPMI ou memória, lê `docs/NOTAS.md`: tem endereços, deslocamentos e o que já falhou.

## Como trabalhar com o Lesano
- Português europeu, respostas curtas, passos claros, comandos prontos a colar.
- Ele testa no telemóvel e devolve fotos. Diz sempre o que deve aparecer e o que cada resultado significa.
- Separa o que foi testado no telemóvel do que só foi compilado ou simulado.
- Um teste por arranque, com a informação de diagnóstico no próprio ecrã.

## Regras
- NUNCA gravar na memória interna do telemóvel: só `fastboot boot`, nunca `fastboot flash` ou `erase`.
- NUNCA publicar nem fazer commit de `backup-platina` (dados únicos do aparelho), ficheiros da Microsoft, FFU, DTB ou `platina-uefi32.img`.
- Não correr `cartao/gravar-cartao.ps1` sem ele pedir: apaga o cartão todo. O cartão atual está instalado e a funcionar.
- Só leituras no PMIC (SPMI). Não tocar no GPIO 53 (reset do LCD).
- Antes de cada mudança de UEFI, guardar a imagem que funciona (`~/platina-*-OK.img`).

## Comandos
- `uefi/compilar.sh`: copia `uefi/PlatinaPkg` para `~/edk2-arm32`, compila e copia para `/mnt/c/platform-tools`. A fonte certa é a deste repositório.
- `uefi/ecra-vermelho/compilar.sh`: `live.c` + `head.s` para o array `mLive` do `PlatinaBoot.c` (limite: 3024 bytes com 24 de dados).
- `driver/compilar.sh`: `pltouch.c` para `cartao/instalar-toque.ps1`. Se o código não mudar, o resultado é idêntico byte a byte.
- `driver/simulacao/simular.sh`: corre o driver contra um chip a fingir. Correr depois de mexer no toque ou nos botões.
- `testes/psci/compilar.sh`: volta a gerar `testes/psci.py`.
- Cartão: scripts de `cartao/` numa PowerShell de administrador, com o cartão no leitor.
- Arranque: `cd C:\platform-tools; .\fastboot boot platina-uefi32.img`

## Ficheiros fora do repositório (no PC do Lesano)
`~/edk2-arm32`, `~/platina.dtb`, `~/x3/` (disk-upd.img, EFIESP.img, root), `~/w10m/scripts-ok/`, `C:\platform-tools\res1080`, FFU na pasta Downloads do Windows.

## Próximos passos
1. Ecrã inteiro 1080x2280 (plano em `docs/NOTAS.md`).
2. Logo no arranque: perguntar que desenho quer; esconder o texto, mas mostrar os erros. Não copiar logótipos protegidos.
3. Reinício (PS_HOLD em 0x010AC000, sem SMC), USB, Wi-Fi, som, gráfica.
4. Núcleos: parado, ver "PSCI" nas notas.
