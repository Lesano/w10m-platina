#!/usr/bin/env python3
"""Lista as particoes de uma FFU (v1) e extrai uma delas (por omissao EFIESP)."""
import struct, sys

def die(msg):
    sys.exit("Erro: " + msg)

def main():
    if len(sys.argv) < 2:
        die("uso: ffu_efiesp.py imagem.ffu [PARTICAO]")
    want = sys.argv[2] if len(sys.argv) > 2 else "EFIESP"
    f = open(sys.argv[1], "rb")

    def align(n, a):
        return (n + a - 1) // a * a

    # cabecalho de seguranca
    cb, sig, chunk_kb, _alg, cat, hsh = struct.unpack("<I12sIIII", f.read(32))
    if sig != b"SignedImage ":
        die("nao parece uma FFU")
    chunk = chunk_kb * 1024
    pos = align(cb + cat + hsh, chunk)
    # cabecalho da imagem
    f.seek(pos)
    cb, sig, manifest, _ = struct.unpack("<I12sII", f.read(24))
    if sig != b"ImageFlash  ":
        die("cabecalho de imagem inesperado")
    pos = align(pos + cb + manifest, chunk)
    # cabecalho do store
    f.seek(pos)
    head = f.read(248)
    major = struct.unpack_from("<H", head, 4)[0]
    if major != 1:
        die("store versao %d, este script so trata a 1" % major)
    block, wcount, wlen, _vcount, vlen = struct.unpack_from("<5I", head, 204)
    f.seek(pos + 248 + vlen)
    desc = f.read(wlen)
    data = align(pos + 248 + vlen + wlen, block)

    blocks, o, src = {}, 0, data
    for _ in range(wcount):
        nloc, nblk = struct.unpack_from("<II", desc, o)
        o += 8
        for _ in range(nloc):
            method, index = struct.unpack_from("<II", desc, o)
            o += 8
            if method == 0:                     # a contar do inicio do disco
                for i in range(nblk):
                    blocks[index + i] = src + i * block
        src += nblk * block

    def read(offset, length):
        out = bytearray()
        while length:
            b, inside = divmod(offset, block)
            n = min(block - inside, length)
            if b in blocks:
                f.seek(blocks[b] + inside)
                out += f.read(n)
            else:
                out += bytes(n)
            offset += n
            length -= n
        return bytes(out)

    for ss in (512, 4096):
        gpt = read(ss, 92)
        if gpt[:8] == b"EFI PART":
            break
    else:
        die("nao encontrei a GPT")
    entries = struct.unpack_from("<Q", gpt, 72)[0]
    count, size = struct.unpack_from("<II", gpt, 80)
    table = read(entries * ss, count * size)

    found = None
    for i in range(count):
        e = table[i * size:(i + 1) * size]
        if e[:16] == bytes(16):
            continue
        first, last = struct.unpack_from("<QQ", e, 32)
        name = e[56:128].decode("utf-16le").rstrip("\0")
        mib = (last - first + 1) * ss / 1048576
        print("  %-24s %10.1f MiB" % (name, mib))
        if name.upper() == want.upper():
            found = (first * ss, (last - first + 1) * ss)

    if not found:
        die("particao %s nao encontrada" % want)
    start, length = found
    with open(want + ".img", "wb") as out:
        for off in range(0, length, 1 << 20):
            out.write(read(start + off, min(1 << 20, length - off)))
    print("Extraido: %s.img (%d bytes)" % (want, length))

main()
