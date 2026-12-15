"""Lê um .state do RetroArch (RZIP v1 zlib / v2 zstd, contêiner RASTATE) e devolve o bloco MEM do núcleo,
que o mdtest carrega com md.load_state(ler_state(caminho)) na mesma ROM. Uso: python estado_retroarch.py ARQ"""
import struct, zlib, sys
def ler_state(path):
    d = open(path, "rb").read()
    if d[:6] == b"#RZIPv":
        ver = d[6]
        csz, tot = struct.unpack_from("<IQ", d, 8)
        p, out = 20, b""
        while p < len(d):
            n, = struct.unpack_from("<I", d, p); p += 4
            blk = d[p:p+n]; p += n
            if blk[:4] == b"\x28\xb5\x2f\xfd":
                import zstandard; out += zstandard.ZstdDecompressor().decompress(blk, max_output_size=csz)
            else:
                out += zlib.decompress(blk)
        d = out
    if d[:7] == b"RASTATE":
        p = 8
        while p < len(d):
            tag = d[p:p+4]; n, = struct.unpack_from("<I", d, p+4); p += 8
            if tag == b"MEM ": return d[p:p+n]
            p += (n + 7) & ~7
    return d
if __name__ == "__main__":
    s = ler_state(sys.argv[1]); print(len(s), s[:16])
