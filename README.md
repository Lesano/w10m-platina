# Windows 10 Mobile no Xiaomi Mi 8 Lite (platina)

Port experimental do Windows 10 Mobile ARM32 (imagem do HP Elite x3, 10.0.14393.953) para o Xiaomi Mi 8 Lite (Snapdragon 660). O sistema arranca de um cartão microSD através de um UEFI EDK2 de 32 bits carregado para a RAM com `fastboot boot`. A memória interna do telemóvel não é alterada.

## O que funciona

| Componente | Estado |
|---|---|
| UEFI ARM32 (EDK2) | Funciona |
| Arranque pelo microSD até ao ecrã de boas-vindas | Funciona, estável |
| Ecrã | 1080x2280, sem aceleração (sem faixa em cima; fica uma faixa preta em baixo) |
| Escala da interface (250%) | Funciona |
| Toque (Novatek NT36672) | Funciona |
| Botões de ligar e volume | Funcionam |
| Mais do que 1 núcleo | Não: o firmware bloqueia nas chamadas PSCI |
| Tirar a faixa preta de baixo | Por fazer: obriga a alterar o uixmobile.dll, que parte a assinatura |
| Reinício, USB, Wi-Fi, som, gráfica, rede móvel | Por fazer |

## Avisos

- Projeto para experimentar, não para uso diário. Usa-o por tua conta e risco.
- `cartao/gravar-cartao.ps1` apaga o cartão microSD todo.
- O UEFI altera em memória uma verificação de assinaturas do Windows, para aceitar o driver do toque.
- Este repositório **não inclui** ficheiros da Microsoft nem da Xiaomi. É preciso ter a FFU do HP Elite x3 e o DTB do telemóvel. As imagens compiladas (`platina-uefi32.img`) levam ficheiros da Microsoft dentro, por isso não devem ser publicadas.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `uefi/` | `PlatinaPkg` para o EDK2 e o ecrã vermelho de erros do Windows |
| `driver/` | Driver do toque e dos botões, com simulação para correr no PC |
| `cartao/` | Scripts que criam e preparam o microSD |
| `testes/` | Testes de hardware (núcleos/PSCI, toque) |
| `ferramentas/` | Leitura de FFU, NTFS, registo, DTB e código ARM32 |
| `docs/` | O que se descobriu sobre o aparelho e o sistema |
| `historico/` | Scripts antigos, só para consulta |

## Compilar

Em Ubuntu (WSL), com o EDK2 `edk2-stable202505` em `~/edk2-arm32`:

```bash
sudo apt install clang lld llvm python3 gcc-arm-linux-gnueabi binutils-arm-none-eabi abootimg
driver/compilar.sh          # driver -> cartao/instalar-toque.ps1
uefi/compilar.sh            # UEFI -> C:\platform-tools\platina-uefi32.img
```

Arrancar, na PowerShell:

```powershell
cd C:\platform-tools; .\fastboot boot platina-uefi32.img
```

## Créditos

- [op3w10m](https://github.com/chivchivooo/op3w10m), de chivchivooo (licença MIT, em `LICENSES/`): inspiração do projeto e base do driver do toque.
- [EDK2 / TianoCore](https://github.com/tianocore/edk2).
