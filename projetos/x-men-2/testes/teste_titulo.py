"""Tela de título do passo 8 (titulo.asm): "CLONE WARS PLUS" e "MOD BY STEVEMAUCARATER - 2026".

Cada ROM roda num processo (um MD por processo) até o título completo (crédito no plano A e a linha
CLONE WARS parada em y 143) e devolve planos A e B (colunas 0..39), sprites e a linha ampliada
desenhada a partir da VRAM. Confere, nos núcleos normal e Wide:
- linha 21 do plano A = o crédito novo nas colunas 6..34 (janela 5..34; 29 letras, como o original);
- a linha ampliada mede 240 px, de x 40 a 279 (centrada e dentro da 4:3), e é pixel a pixel o quadro 1
  da definição nova; os primeiros 160 px dela são o CLONE WARS do original;
- nada mais mudou: planos A e B iguais ao original fora da linha 21, sprites fora da linha iguais.
Rodar: python teste_titulo.py [ROM]   (ROM original para comparar: roms/ do repositório)
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

CREDITO = "MOD BY STEVEMAUCARATER - 2026"
LINHA_Y = 143
JT_ARTE = 0xFE4                 # jt[440] (jmp Art_CerebroSpr): ponteiro da definição


def sprites(v):
    out, i = [], 0
    for _ in range(80):
        o = 0xF000 + i * 8
        y = ((v[o] << 8 | v[o + 1]) & 0x3FF) - 128
        s = v[o + 2] & 15
        a = v[o + 4] << 8 | v[o + 5]
        x = ((v[o + 6] << 8 | v[o + 7]) & 0x1FF) - 128
        out.append((x, y, s, a))
        i = v[o + 3] & 0x7F
        if not i:
            break
    return out


def pixel_tile(v, t, xx, yy):
    by = v[(t & 0x7FF) * 32 + yy * 4 + xx // 2]
    return by >> 4 if xx % 2 == 0 else by & 15


def coleta(rom, wide):
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    md.run_until(lambda m: m.r16(xm2.CENA) == xm2.CENA_LOGO, 3000)

    def pronto(m):
        v = m.vram()
        return (v[0xE000 + (21 * 64 + 6) * 2 + 1] & 0xFF) != 0xC0 and \
            sum(1 for s in sprites(v) if s[1] == LINHA_Y) >= 5
    md.run_until(pronto, 2400)
    md.run(30)
    v = md.vram()
    planos = {n: [[v[b + (y * 64 + x) * 2] << 8 | v[b + (y * 64 + x) * 2 + 1] for x in range(40)]
                  for y in range(28)] for n, b in (("A", 0xE000), ("B", 0x0000))}
    spr = sprites(v)
    linha = [s for s in spr if s[1] == LINHA_Y]
    x0 = min(s[0] for s in linha)
    x1 = max(s[0] + ((s[2] >> 2) + 1) * 8 for s in linha)
    img = [[0] * (x1 - x0) for _ in range(16)]
    for x, y, s, a in linha:
        w, h = (s >> 2) + 1, (s & 3) + 1
        for tx in range(w):
            for ty in range(h):
                for yy in range(8):
                    for xx in range(8):
                        img[ty * 8 + yy][x - x0 + tx * 8 + xx] = pixel_tile(v, a + tx * h + ty, xx, yy)
    return dict(planos=planos, outros=[s for s in spr if s[1] != LINHA_Y], x0=x0, x1=x1, img=img,
                cena=md.r16(xm2.CENA))


def quadro1(rom):
    """Quadro 1 da definição para onde a tabela de saltos aponta, desenhado (240 ou 160 x 16)."""
    d = Path(rom).read_bytes()
    b = struct.unpack(">I", d[JT_ARTE:JT_ARTE + 4])[0]
    o = b + 0x24 + 0x14
    l, t, r, bb = struct.unpack(">4b", d[o:o + 4])
    pc, pl = d[o + 0x10], struct.unpack(">H", d[o + 0x12:o + 0x14])[0]
    px = [[0] * (r - l) for _ in range(bb - t)]
    for p in range(pc):
        x, y, a, to = struct.unpack(">hhHH", d[b + pl + p * 8:b + pl + p * 8 + 8])
        w, h = ((a & 15) >> 2) + 1, (a & 3) + 1
        for tx in range(w):
            for ty in range(h):
                tb = b + to + (tx * h + ty) * 32
                for yy in range(8):
                    for xx in range(8):
                        by = d[tb + yy * 4 + xx // 2]
                        v = by >> 4 if xx % 2 == 0 else by & 15
                        if v:
                            px[y - t + ty * 8 + yy][x - l + tx * 8 + xx] = v
    return px


def roda(rom, wide):
    r = subprocess.run([sys.executable, __file__, "--coleta", str(rom), "1" if wide else "0"],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def texto(linha):
    return "".join(chr((c & 0x7FF) - 0x6C0 + 0x20) if 0x6C0 <= (c & 0x7FF) < 0x700 else "|" for c in linha)


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_ORIGINAL)
    esperado = quadro1(rom)
    falhas = 0
    for wide in (False, True):
        nome = "wide" if wide else "normal"
        m, o = roda(rom, wide), roda(xm2.ROM_ORIGINAL, wide)
        erros = []
        lin = texto(m["planos"]["A"][21][5:35])
        if lin != " " + CREDITO:
            erros.append(f"linha 21: [{lin}]")
        if (m["x0"], m["x1"]) != (40, 280):
            erros.append(f"linha CLONE WARS PLUS em x {m['x0']}..{m['x1'] - 1}, esperado 40..279")
        if m["img"] != esperado:
            erros.append("pixels da linha ampliada diferentes do quadro 1 da definição")
        if [r[2:162] for r in m["img"]] != [r[:160] for r in o["img"]]:
            erros.append("CLONE WARS diferente do original")
        for p in "AB":
            dif = [(y, x) for y in range(28) for x in range(40)
                   if m["planos"][p][y][x] != o["planos"][p][y][x] and not (p == "A" and y == 21)]
            if dif:
                erros.append(f"plano {p}: {len(dif)} células diferentes, ex. {dif[:5]}")
        if m["outros"] != o["outros"]:
            erros.append(f"sprites fora da linha: mod {len(m['outros'])}, original {len(o['outros'])}")
        print(f"{nome}: linha 21 [{lin}], CLONE x {m['x0']}..{m['x1'] - 1}, "
              f"{'OK' if not erros else 'FALHOU: ' + '; '.join(erros)}")
        falhas += bool(erros)
    print("teste_titulo:", "OK" if not falhas else "FALHOU")
    return 1 if falhas else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--coleta":
        print(json.dumps(coleta(sys.argv[2], sys.argv[3] == "1")))
        sys.exit(0)
    sys.exit(main())
