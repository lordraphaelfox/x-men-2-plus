"""Gera patch/rostos.inc: arte da fileira de rostos do passo 5 (troca dinâmica).

Tudo sai da ROM original, pelo mdtest (sem arte nova desenhada à mão, exceto barra, canto e seta):
- rostos: os 7 retratos da tela de seleção (cena 18, com Magneto), 24x24 úteis, recortados no meio
  (16x16, só o rosto); já usam a paleta 1, a mesma em todas as fases (jogadores e HUD);
- letras: a fonte da tela de seleção (tile $6A0 + ASCII, cor principal $F e sombra $E), recolorida
  para a paleta 1 (branco e preto);
- barra de vida (5 níveis: 0, 2, 4, 6 e 8 px cheios por tile), canto do cursor (P1 amarelo, P2
  vermelho) e a seta do menu: desenhados aqui, pixel a pixel.

Rodar de novo só se mudar o desenho:  python projetos\\x-men-2\\patch\\gerar_rostos.py
Formato dos tiles: 4 bits por pixel, 32 bytes; sprites 2x2 em ordem de coluna (sup. esq., inf. esq.,
sup. dir., inf. dir.).
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import xm2  # noqa: E402

SEL_N = 0xFFC6F2          # quantos rostos na seleção
SEL_CURSOR = 0xFFC6D8     # cursor do P1 (+$3C personagem)
SPR = 0xFFE226            # tabela de sprites na RAM

# Paleta 1 do jogo (12 bits BGR), igual em todas as fases (NOTAS: "Passo 5")
PAL1 = [0x000, 0x000, 0x200, 0x402, 0x622, 0xA42, 0x888, 0xC84,
        0xEEE, 0x406, 0x00A, 0x24C, 0x248, 0x48C, 0x2EE, 0x8AC]
RX, RY = 4, 3     # recorte do rosto dentro do retrato 24x24
PRETO, CINZA, BRANCO, VERMELHO, AMARELO, AZUL_ESC = 1, 6, 8, 10, 14, 2


def rgb12(c):
    return ((c & 0xF) * 17, ((c >> 4) & 0xF) * 17, ((c >> 8) & 0xF) * 17)


PAL_RGB = [rgb12(c) for c in PAL1]


def tela_selecao():
    """Leva a original até a seleção depois de Avalon (7 rostos) e devolve (vram, cram, rostos)."""
    md = xm2.abrir(str(xm2.ROM_ORIGINAL))
    xm2.entrar(md)
    md.run(60)
    md.w16(xm2.CENA, 17)
    md.w8(xm2.CENA_FIXADA, 0)
    md.w16(xm2.CENA_FIM, 1)
    md.run_until(lambda m: m.r16(xm2.CENA) == 18, 900)
    md.w16(SEL_N, 0)
    for _ in range(400):
        md.press("START", 2, 20)
        if md.r16(SEL_N) == 7 and md.r32(SEL_CURSOR) >> 16 == 0xFF:
            break
    md.run(200)
    # os 7 retratos: sprites 3x4 (tamanho $0B) lado a lado, mesma altura, x crescente
    i, ret = 0, []
    for _ in range(80):
        a = SPR + 8 * i
        if md.r8(a + 2) == 0x0B:
            ret.append((md.r16(a), md.r16(a + 6), md.r16(a + 4)))
        i = md.r8(a + 3)
        if i == 0:
            break
    from collections import Counter
    linha = Counter(y for y, _, _ in ret).most_common(1)[0][0]   # a fileira (o boneco grande também é 3x4)
    ret = sorted((x, t) for y, x, t in ret if y == linha)
    assert len(ret) == 7, f"achei {len(ret)} retratos"
    return md.vram(), md.cram(), [t & 0x7FF for _, t in ret]


def pixel(vram, tile, x, y):
    b = vram[tile * 32 + y * 4 + x // 2]
    return (b >> 4) if x % 2 == 0 else (b & 15)


def rosto(vram, base):
    """Retrato 24x24 (sprite 3x4 em coluna; as 8 linhas de baixo são vazias) -> recorte central 16x16
    (x 4-19, y 3-18: o rosto). O retrato já usa a paleta 1: os índices passam direto (0 vira preto).
    Reduzir 24 -> 16 pela média borrava; o recorte fica nítido e reconhecível."""
    return [[pixel(vram, base + ((x + RX) // 8) * 4 + (y + RY) // 8, (x + RX) % 8, (y + RY) % 8) or PRETO
             for x in range(16)] for y in range(16)]


def tiles_de(img, w, h):
    """Imagem (lista de linhas de índices) w x h px -> tiles em ordem de coluna de sprite."""
    out = []
    for tx in range(w // 8):
        for ty in range(h // 8):
            t = bytearray()
            for y in range(8):
                for x in range(0, 8, 2):
                    t.append(img[ty * 8 + y][tx * 8 + x] << 4 | img[ty * 8 + y][tx * 8 + x + 1])
            out.append(bytes(t))
    return out


def letra(vram, ch):
    t = 0x6A0 + ord(ch)
    mapa = {0: 0, 0xF: BRANCO, 0xE: PRETO}
    return [[mapa.get(pixel(vram, t, x, y), BRANCO) for x in range(8)] for y in range(8)]


def barra(cheio):
    """Metade (8 px) da barra de vida: linha 0 e 4 pretas (borda), 1-3 vermelho até `cheio` px."""
    img = [[0] * 8 for _ in range(8)]
    for x in range(8):
        img[0][x] = img[4][x] = PRETO
        for y in (1, 2, 3):
            img[y][x] = (AMARELO if y == 1 else VERMELHO) if x < cheio else AZUL_ESC
    return img


def canto(cor):
    """Canto sup. esq. do cursor (os outros 3 por espelho): L de 2 px de espessura e 6 de braço."""
    img = [[0] * 8 for _ in range(8)]
    for i in range(6):
        for e in range(2):
            img[e][i] = img[i][e] = cor
    return img


def seta():
    img = [[0] * 8 for _ in range(8)]
    for y in range(7):
        n = 4 - abs(y - 3)
        for x in range(n + 1):
            img[y][x + 1] = AMARELO
    return img


def asm_tiles(nome, tiles, coment):
    linhas = [f"; {coment}", f"{nome}:"]
    for t in tiles:
        ws = [int.from_bytes(t[i:i + 4], "big") for i in range(0, 32, 4)]
        linhas.append("        dc.l    " + ",".join(f"${w:08X}" for w in ws))
    return "\n".join(linhas) + "\n"


def main():
    vram, cram, bases = tela_selecao()
    nomes = ["Beast", "Cyclops", "Gambit", "Nightcrawler", "Psylocke", "Wolverine", "Magneto"]
    partes = ["; Gerado por patch/gerar_rostos.py a partir da ROM original. Não editar à mão.\n"]
    rostos = []
    for i, b in enumerate(bases):
        rostos += tiles_de(rosto(vram, b), 16, 16)
    partes.append(asm_tiles("ArteRostos", rostos, "7 rostos 16x16 (4 tiles cada): " + ", ".join(nomes)))
    partes.append(asm_tiles("ArteBarras", [tiles_de(barra(c), 8, 8)[0] for c in (0, 2, 4, 6, 8)],
                            "barra de vida: 0, 2, 4, 6, 8 px cheios"))
    partes.append(asm_tiles("ArteCantos", [tiles_de(canto(AMARELO), 8, 8)[0], tiles_de(canto(VERMELHO), 8, 8)[0]],
                            "canto do cursor: P1 amarelo, P2 vermelho"))
    partes.append(asm_tiles("ArteSeta", tiles_de(seta(), 8, 8), "seta do menu"))
    partes.append(asm_tiles("ArteMenu", [tiles_de(letra(vram, c), 8, 8)[0] for c in "CONTINUEREMOVE2P"],
                            "CONTINUE / REMOVE 2P (fonte da seleção)"))
    partes.append(asm_tiles("ArteDigitos", [tiles_de(letra(vram, c), 8, 8)[0] for c in "0123456789"],
                            "0-9 (fonte da seleção; passo 6, slots do save)"))
    texto = "\n".join(partes)
    (AQUI / "rostos.inc").write_text(texto, encoding="utf-8")
    # prévia para conferir (fora do git: build/)
    try:
        from PIL import Image
        img = Image.new("RGB", (7 * 20, 20))
        for i in range(7):
            for tx in range(2):
                for ty in range(2):
                    t = rostos[i * 4 + tx * 2 + ty]
                    for y in range(8):
                        for x in range(8):
                            p = (t[y * 4 + x // 2] >> (4 if x % 2 == 0 else 0)) & 15
                            img.putpixel((i * 20 + tx * 8 + x, ty * 8 + y), PAL_RGB[p] if p else (0, 90, 0))
        (AQUI.parent / "build").mkdir(exist_ok=True)
        img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(AQUI.parent / "build" / "rostos.png")
    except ImportError:
        pass
    print(f"rostos.inc: {len(rostos)} tiles de rosto + 5 barras + 2 cantos + seta + 26 letras + 10 dígitos")


if __name__ == "__main__":
    main()
