"""Gera patch/titulo_plus.inc: a definição de sprite da Cerebro (Art_CerebroSpr, ROM $618DE) com o
quadro 1 ("CLONE WARS", que a tela de título amplia por software) trocado por "CLONE WARS PLUS".

- Cópia inteira da definição ($149C bytes); os deslocamentos internos continuam valendo porque o
  que é novo vai no fim: lista de peças do quadro 1 (as 8 originais, 38 px para a esquerda, mais 2
  peças 4x2) e os 16 tiles do " PLUS".
- Caixa do quadro 1: (-80,-18,80,-2) -> (-120,-18,120,-2), 240 px: na tela x 40..279, dentro da 4:3.
- Letras: L e S copiadas do CLONE WARS; P = A sem a perna direita abaixo da barra; U = topo das
  hastes do L, lados e fundo do O (a fonte não tem P nem U). Espaçamento: o mesmo entre E e W (12 px)
  e 2-3 px entre letras.

Rodar de novo só se mudar o desenho:  python projetos\\x-men-2\\patch\\gerar_titulo.py
"""
import struct
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROM = AQUI.parents[2] / "roms" / "X-Men 2 - Clone Wars (USA, Europe).bin"
DEF, TAM = 0x618DE, 0x149C
d = ROM.read_bytes()
orig = bytearray(d[DEF:DEF + TAM])
F1 = 0x24 + 0x14                  # registro do quadro 1


def pecas(f):
    o = 0x24 + f * 0x14
    pc, pl = orig[o + 0x10], struct.unpack(">H", orig[o + 0x12:o + 0x14])[0]
    return [struct.unpack(">hhHH", orig[pl + p * 8:pl + p * 8 + 8]) for p in range(pc)]


def desenha(f):
    l, t, r, b = struct.unpack(">4b", orig[0x24 + f * 0x14:0x28 + f * 0x14])
    px = [[0] * (r - l) for _ in range(b - t)]
    for x, y, a, to in pecas(f):
        s = a & 15
        w, h = (s >> 2) + 1, (s & 3) + 1
        assert a & 0x1800 == 0
        for tx in range(w):
            for ty in range(h):
                tb = to + (tx * h + ty) * 32
                for yy in range(8):
                    for xx in range(8):
                        by = orig[tb + yy * 4 + xx // 2]
                        v = by >> 4 if xx % 2 == 0 else by & 15
                        if v:
                            px[y - t + ty * 8 + yy][x - l + tx * 8 + xx] = v
    return px


px = desenha(1)                   # 160x16; letras em C 0, L 17, O 32, N 49, E 66, W 92, A 110, R 128, S 146


def glifo(a, b):
    return [row[a:b + 1] for row in px]


A, L, O, S = glifo(110, 124), glifo(17, 29), glifo(32, 45), glifo(146, 159)
P = [r[:] for r in A]
for y in range(9, 16):
    P[y][-3:] = [0, 0, 0]
U = [[0] * 14 for _ in range(16)]
for y in range(13):
    if y >= 10:
        U[y] = O[y][:]
    else:
        U[y][0:3] = L[y][0:3] if y < 3 else O[y][0:3]
        U[y][11:14] = L[y][0:3] if y < 3 else O[y][11:14]
plus = [[0] * 64 for _ in range(16)]
for g, x0 in ((P, 0), (L, 17), (U, 33), (S, 50)):
    for y in range(16):
        for x, v in enumerate(g[y]):
            if v:
                plus[y][x0 + x] = v


def tiles(x0):                    # peça 4x2, coluna a coluna
    out = bytearray()
    for tx in range(4):
        for ty in range(2):
            for yy in range(8):
                for xx in range(0, 8, 2):
                    lin = plus[ty * 8 + yy]
                    out.append(lin[x0 + tx * 8 + xx] << 4 | lin[x0 + tx * 8 + xx + 1])
    return out


ESQ, DESL = -120, -38             # caixa nova; "CLONE WARS" começa em x 2 de 240 (conteúdo 236 px)
lista = bytearray()
for x, y, a, t in pecas(1):
    lista += struct.pack(">hhHH", x + DESL, y, a, t)
pl = len(orig)
td = pl + len(lista) + 16
for i in range(2):                # " PLUS": P começa 172 px depois do C
    lista += struct.pack(">hhHH", ESQ + 2 + 172 + 32 * i, -18, 0x7D, td + 256 * i)
novo = orig + lista + tiles(0) + tiles(32)
struct.pack_into(">4b", novo, F1, -120, -18, 120, -2)
novo[F1 + 0x10] += 2
novo[F1 + 0x11] += 16
struct.pack_into(">H", novo, F1 + 0x12, pl)

linhas = ["; Gerado por gerar_titulo.py: Art_CerebroSpr com \"CLONE WARS PLUS\" no quadro 1. Não editar.",
          "ArteCerebroPlus:"]
for i in range(0, len(novo), 16):
    linhas.append("        dc.b    " + ",".join("$%02X" % b for b in novo[i:i + 16]))
(AQUI / "titulo_plus.inc").write_text("\n".join(linhas) + "\n", encoding="utf-8")
for row in plus[:13]:
    print("".join(" .:-=+*#%@ABCDEF"[v] for v in row))
print(f"titulo_plus.inc: {len(novo)} bytes")
