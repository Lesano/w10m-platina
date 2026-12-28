#!/usr/bin/env bash
# Primeira vez: confirma que o PlatinaPkg que funciona no PC e igual ao deste repositorio e cria o git.
set -euo pipefail
cd "$(dirname "$0")"
TEU="${EDK2:-$HOME/edk2-arm32}/PlatinaPkg"
if [ -d "$TEU" ]; then
  if diff -r "$TEU" uefi/PlatinaPkg > /tmp/platina.diff; then
    echo "PlatinaPkg: igual ao teu"
  else
    cp "$TEU" -rT uefi/PlatinaPkg
    echo "PlatinaPkg: havia diferencas, fiquei com o teu (ver /tmp/platina.diff)"
  fi
else
  echo "Nao encontrei $TEU: uso o do repositorio"
fi
chmod +x uefi/*.sh uefi/PlatinaPkg/build.sh uefi/ecra-vermelho/*.sh driver/*.sh driver/simulacao/*.sh testes/psci/*.sh
for c in git clang ld.lld llvm-objcopy abootimg arm-linux-gnueabi-gcc arm-none-eabi-as; do
  command -v $c > /dev/null || echo "Falta: $c"
done
if [ ! -d .git ]; then
  git init -q -b main
  git add -A
  git -c user.name="${GIT_NOME:-Lesano}" -c user.email="${GIT_EMAIL:-lesano@localhost}" commit -q -m "Windows 10 Mobile no Mi 8 Lite: UEFI, toque, botoes e escala"
  echo "Git criado, com o primeiro commit"
fi
echo "Pronto."
