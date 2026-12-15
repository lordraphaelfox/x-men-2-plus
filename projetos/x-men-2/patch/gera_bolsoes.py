"""Gera patch/bolsoes.inc: os bolsões fechados de cada fase (espaço vazio sem ligação com o lugar onde a
fase começa) que o teleporte do Nightcrawler alcança. Ninguém entra neles no jogo original; quem fica
neles prende a equipe. Cobre cada bolsão com retângulos de blocos (32 px) que não tocam a área da fase.

    python projetos/x-men-2/patch/gera_bolsoes.py          (da raiz; roda a ROM original no mdtest)
"""
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import xm2  # noqa: E402

# Fora da tabela: 41 (cada sala é um bolsão legítimo, a câmera é que limita) e 43 (o jogo abre a
# parede do bolsão da direita depois dos clones).
CENAS = [c for c in xm2.FASES if c not in (41, 43)]
ALCANCE = 8         # blocos de parede: a viagem vai no máximo a 176 px da altura segura; com folga


def mapa(md):
    bg = md.r8(xm2.SOLIDO_BG)
    larg, alt = md.r16(0xFFC786 if bg else 0xFFC792), md.r16(0xFFC784 if bg else 0xFFC788)
    return [[not xm2.solido(md, x * 32 + 16, y * 32 + 16) for x in range(larg)] for y in range(alt)]


def componentes(vazio):
    alt, larg, dono, partes = len(vazio), len(vazio[0]), {}, []
    for y in range(alt):
        for x in range(larg):
            if not vazio[y][x] or (x, y) in dono:
                continue
            pilha, parte = [(x, y)], set()
            dono[(x, y)] = len(partes)
            while pilha:
                a, b = pilha.pop()
                parte.add((a, b))
                for u, v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= u < larg and 0 <= v < alt and vazio[v][u] and (u, v) not in dono:
                        dono[(u, v)] = len(partes)
                        pilha.append((u, v))
            partes.append(parte)
    return partes, dono


def retangulos(parte, proibido, larg, alt):
    """Guloso: cresce cada retângulo enquanto não tocar a área da fase (parede pode)."""
    falta, out = set(parte), []
    while falta:
        x0, y0 = min(falta, key=lambda c: (c[1], c[0]))
        x1, y1 = x0, y0
        mudou = True
        while mudou:
            mudou = False
            for nx0, ny0, nx1, ny1 in ((x0, y0, x1 + 1, y1), (x0, y0, x1, y1 + 1), (x0 - 1, y0, x1, y1)):
                if nx0 < 0 or nx1 >= larg or ny1 >= alt:
                    continue
                cel = {(x, y) for x in range(nx0, nx1 + 1) for y in range(ny0, ny1 + 1)}
                novas = cel - {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
                if not (cel & proibido) and novas & falta:
                    x0, y0, x1, y1, mudou = nx0, ny0, nx1, ny1, True
        out.append((x0, y0, x1, y1))
        falta -= {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    return out


def uma(cena):
    md = xm2.abrir(str(xm2.ROM_ORIGINAL))
    xm2.entrar(md)
    md.run(60)
    if cena:
        xm2.ir_para_cena(md, cena)
    md.run(30)
    vazio = mapa(md)
    partes, dono = componentes(vazio)
    px, py = xm2.pos(md)
    area = partes[dono[(px >> 5, (py - 20) >> 5)]]
    for parte in partes:
        if parte is area:
            continue
        perto = any((x + dx * k, y + dy * k) in area for x, y in parte for k in range(1, ALCANCE + 1)
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if perto:
            for r in retangulos(parte, area, len(vazio[0]), len(vazio)):
                print(cena, *r)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        uma(int(sys.argv[1]))
        sys.exit()
    linhas = ["; Gerado por gera_bolsoes.py: cena, bloco x0, y0, x1, y1 (words, 32 px, inclusive); fim = $FFFF",
              "BolsoesNC:"]
    for c in CENAS:
        r = subprocess.run([sys.executable, __file__, str(c)], capture_output=True, text=True, check=True)
        for ln in r.stdout.splitlines():
            linhas.append("        dc.w    " + ",".join(ln.split()) + f"   ; {xm2.FASES[c]}")
    linhas.append("        dc.w    $FFFF")
    (AQUI / "bolsoes.inc").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{len(linhas) - 3} retângulos")
