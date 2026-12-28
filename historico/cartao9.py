#!/usr/bin/env python3
"""Prepara o UEFI para o driver do toque no Windows.
Uso (em ~/edk2-arm32): cartao9.py
 - tira o teste do toque (toque.py), se la estiver
 - acrescenta o aparelho PLAT0001 as tabelas ACPI
 - deixa o Windows usar drivers sem assinatura da Microsoft (como o op3w10m)"""
import re, sys

AML = """
    0x10, 0x46, 0x07, 0x5C, 0x5F, 0x53, 0x42, 0x5F, 0x5B, 0x82, 0x41, 0x05,
    0x53, 0x44, 0x43, 0x32, 0x08, 0x5F, 0x48, 0x49, 0x44, 0x0C, 0x41, 0xD0,
    0x0D, 0x40, 0x08, 0x5F, 0x55, 0x49, 0x44, 0x0A, 0x02, 0x08, 0x5F, 0x43,
    0x43, 0x41, 0x00, 0x08, 0x5F, 0x43, 0x52, 0x53, 0x11, 0x1A, 0x0A, 0x17,
    0x86, 0x09, 0x00, 0x01, 0x00, 0x40, 0x08, 0x0C, 0x00, 0x10, 0x00, 0x00,
    0x89, 0x06, 0x00, 0x01, 0x01, 0x9D, 0x00, 0x00, 0x00, 0x79, 0x00, 0x5B,
    0x82, 0x12, 0x43, 0x41, 0x52, 0x44, 0x08, 0x5F, 0x41, 0x44, 0x52, 0x0A,
    0x08, 0x08, 0x5F, 0x52, 0x4D, 0x56, 0x00, 0x5B, 0x82, 0x1A, 0x54, 0x43,
    0x48, 0x50, 0x08, 0x5F, 0x48, 0x49, 0x44, 0x0D, 0x50, 0x4C, 0x41, 0x54,
    0x30, 0x30, 0x30, 0x31, 0x00, 0x08, 0x5F, 0x55, 0x49, 0x44, 0x00,
"""

CI = r'''  // CI-INICIO
  // SepInitializeCodeIntegrity: passar 0 ao CiInitialize (drivers sem assinatura)
  Site = Kernel + 0x405C14;
  if ((Translate (Table, Site + Delta) == Site) && (RD32 (Site) == 0x46284632) && (RD32 (Site + 4) == 0xFED8F4C8)) {
    RD16 (Site + 2) = 0x2000;
    Flush (Site, 4);
    DEBUG ((DEBUG_ERROR, "drivers sem assinatura: sim\n"));
  } else {
    DEBUG ((DEBUG_ERROR, "drivers sem assinatura: NAO, kernel diferente\n"));
  }

  // CI-FIM
'''

def main():
    if len(sys.argv) != 1:
        sys.exit(__doc__)
    b = 'PlatinaPkg/Library/PlatinaBootLib/PlatinaBoot.c'
    a = 'PlatinaPkg/Drivers/PlatinaAcpiDxe/PlatinaAcpiDxe.c'
    s, t = open(b).read(), open(a).read()
    s = re.sub(r'// TOQUE-INICIO\n.*?// TOQUE-FIM\n\n', '', s, flags=re.S).replace('  TestTouch ();\n', '')
    s = re.sub(r'  // CI-INICIO\n.*?  // CI-FIM\n', '', s, flags=re.S)
    mark = '  // KeBugCheckEx + 0x10 e um BL para KeBugCheck2\n'
    if s.count(mark) != 1:
        sys.exit('PlatinaBoot.c diferente do esperado')
    s = s.replace(mark, CI + mark)
    t, n = re.subn(r'(  UINT8 +Aml\[)\d+(\];\n\} mDsdt = \{\n  \{ 0 \}, \{).*?(  \}\n\};\n#pragma pack\(\)\n// DSDT-FIM)',
                   lambda m: m[1] + '119' + m[2] + AML + m[3], t, flags=re.S)
    if n != 1:
        sys.exit('PlatinaAcpiDxe.c diferente do esperado')
    open(b, 'w').write(s)
    open(a, 'w').write(t)
    print('UEFI pronto para o driver do toque')

main()
