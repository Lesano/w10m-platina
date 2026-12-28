#!/usr/bin/env bash
# Copia o PlatinaPkg deste repositorio para o EDK2, compila e copia para C:\platform-tools.
# Uso: uefi/compilar.sh [platina.dtb] [disk-upd.img]     (EDK2=pasta para mudar o ~/edk2-arm32)
set -euo pipefail
cd "$(dirname "$0")"
EDK2="${EDK2:-$HOME/edk2-arm32}"
DTB="$(realpath "${1:-$HOME/platina.dtb}")"
DISCO="$(realpath "${2:-$HOME/x3/disk-upd.img}")"
[ -f "$EDK2/edksetup.sh" ] || { echo "Falta o EDK2 em $EDK2"; exit 1; }
rm -rf "$EDK2/PlatinaPkg.novo"
cp -r PlatinaPkg "$EDK2/PlatinaPkg.novo"
rm -rf "$EDK2/PlatinaPkg"
mv "$EDK2/PlatinaPkg.novo" "$EDK2/PlatinaPkg"
chmod +x "$EDK2/PlatinaPkg/build.sh"
"$EDK2/PlatinaPkg/build.sh" "$DTB" "$DISCO"
