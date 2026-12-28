#!/bin/bash
# Uso (a partir de ~/edk2-arm32):  PlatinaPkg/build.sh platina.dtb disk.img
DTB="$(realpath "${1:?indica o platina.dtb}")"
DISK="$(realpath "${2:?indica o disk.img}")"
[ -f "$DTB" ] && [ "$(stat -c %s "$DISK")" = 50331648 ] || { echo "Falta o dtb, ou o disk.img nao tem 48 MiB"; exit 1; }
cd "$(dirname "$0")/.." || exit 1
set --
source edksetup.sh
set -e -o pipefail
export GCC5_ARM_PREFIX=arm-linux-gnueabi-
rm -f platina-uefi32.img
build -n 1 -a ARM -t GCC5 -b DEBUG -p PlatinaPkg/PlatinaPkg.dsc 2>&1 | tee platina-build.log
OUT=Build/Platina-ARM/DEBUG_GCC5
arm-none-eabi-as -march=armv7-a PlatinaPkg/Shim/shim.S -o $OUT/shim.o
arm-none-eabi-ld -Ttext=0 $OUT/shim.o -o $OUT/shim.elf
arm-none-eabi-objcopy -O binary $OUT/shim.elf $OUT/shim.bin
cat $OUT/shim.bin $OUT/FV/PLATINA_EFI.fd "$DTB" > $OUT/kernel32
abootimg --create platina-uefi32.img -k $OUT/kernel32 -r "$DISK"
cp platina-uefi32.img /mnt/c/platform-tools/ && echo 'Copiado para C:\platform-tools'
