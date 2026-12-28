SECTIONS { . = 0x80008000; .head : { *(.head) } .text : { *(.text*) *(.rodata*) } .data : { *(.data*) } _end = .; . = 0x9F410000; .bss (NOLOAD) : { *(.bss*) } /DISCARD/ : { *(.ARM.*) *(.comment) } }
