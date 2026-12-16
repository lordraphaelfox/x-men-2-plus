"""Passo 3 (poderes): mede por RAM na ROM dada e na original e compara.
Rodar: python teste_poderes.py [ROM]. Sai 0 se passou, 1 se falhou.
`python teste_poderes.py --medir ROM` só mede e imprime JSON (a original roda num segundo
processo: um MD por processo).

Medidas (endereços no NOTAS.md, "Poderes do passo 3"):
- Nightcrawler: teleporte para a direita através da parede de 1 bloco de SentinelsD1 (bloco 28,14),
  para cima através do bloco do teto ali mesmo, para baixo através do piso de SentinelsB1 (bloco 45,6);
  para cima no começo de SentinelsD1 (para dentro do bloco do teto: tem de voltar ao chão) e para a
  esquerda no começo (sai do mapa: tem de voltar). Vida e vidas não mudam.
- Magneto: deslocamento em 30 quadros segurando o C do segundo aperto no ar com cada direção; queda ao soltar; tiro no
  ar (B) passa pelos estados de tiro do original, com animação e o globo, e volta a voar.
- Cyclops: até onde o raio vai (corte da sonda, em px de tela) reto, para cima e na diagonal; e se o
  raio sai reto: em cada quadro, na tabela de sprites da RAM, as peças repetidas (mesmo tile, tamanho e
  espelho) têm o mesmo y no raio reto e o mesmo x no vertical (bug da v0.2: subiam em degrau). Nos 3
  níveis de força, parado, andando e pulando (câmera em movimento vertical).
- Gambit: x de tela da carta no último quadro antes de sumir; quadros na animação de espera em 60 s
  parado.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P = xm2.P1
VISTA_DIR = 320                     # VISTA_DIR do main.asm (4:3)
CARTA = 0xFFE95E                    # 3 registros de $10: +0 x (24.8), +$E tipo ($FF livre)
GLOBO = 0xFFE8AE                    # globo magnético do Magneto (objeto; vtable 0 = livre)
ANIM_ESPERA_GAMBIT = 0x1CEC6E       # registro do Gambit +$44 (= olhar para cima)
TIRO_AR = (0x1CDEB2, 0x1CDDA4)      # Magneto_StateAirShot, Magneto_StateAirShotEnd


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def estado(md):
    return md.r32(P + 0x5C)


def parado(md, n=60):
    md.run(n)


def nc_teleporte(md, cena, bloco, dirs, carga):
    """Nightcrawler parado no chão em `bloco` (cx, cy) de `cena` (None = onde a fase começa);
    segura A `carga` quadros, aponta e solta. Devolve posição final, vida e vidas."""
    xm2.com_xmen(md, xm2.NIGHTCRAWLER, cena)
    md.run(30)
    if bloco:
        x, y = bloco[0] * 32 + 12, bloco[1] * 32 + 16
        cam = md.r32(0xFFCC4A) & 0xFFFFFF   # g_Camera: leva a câmera de verdade; fora da vista dela a
        md.w16(cam + 0x30, max(0, x - 160))  # vigia do Nightcrawler o traz de volta (como deve)
        md.w16(cam + 0x32, max(0, y - 140))
        xm2.teleporte(md, x, y, quadros=150)
    x0, y0 = xm2.pos(md)
    vida, vidas = xm2.vida(md), md.r16(xm2.P1_VIDAS)
    md.run(carga, "A")
    md.run(3, "A", *dirs)
    md.run(1, *dirs)
    md.run(150)
    x, y = xm2.pos(md)
    return {"de": [x0, y0], "para": [x, y], "vida": [vida, xm2.vida(md)],
            "vidas": [vidas, md.r16(xm2.P1_VIDAS)], "solido": xm2.solido(md, x, y - 24),
            "no_chao": not (md.r16(P + 4) & 0x1000)}


def magneto(md, voo="C"):
    """voo: o botão que voa (C no mod desde a v0.15, apertado de novo no ar; A no original)."""
    xm2.com_xmen(md, xm2.MAGNETO, 25)       # SavageC1, céu aberto
    md.run(60)
    md.run(6, "C")
    md.run(4)
    md.run(1, voo)
    md.run(10, voo)
    r = {}
    for nome, b in (("cima", ["UP"]), ("direita", ["RIGHT"]), ("baixo", ["DOWN"]),
                    ("esquerda", ["LEFT"]), ("diagonal", ["UP", "RIGHT"])):
        md.run(20, voo)                     # parado no ar: freia
        x0, y0 = xm2.pos(md)
        md.run(30, voo, *b)
        x1, y1 = xm2.pos(md)
        r[nome] = [x1 - x0, y1 - y0]
    md.run(10, voo)
    # tiro no ar segurando A
    estados, anims, globo = set(), set(), 0
    md.run(3, voo, "B")
    for _ in range(40):
        md.run(1, voo)
        estados.add(estado(md))
        if estado(md) in TIRO_AR:
            anims.add(md.r32(P + 0x44))
        globo = max(globo, 1 if md.r32(GLOBO) else 0)
    r["tiro_estados"] = sorted(e for e in estados if e in TIRO_AR)
    r["tiro_anim_ok"] = 0 not in anims and bool(anims)
    r["globo"] = globo
    x0, y0 = xm2.pos(md)
    md.run(30, voo, "RIGHT")
    r["depois_do_tiro"] = xm2.pos(md)[0] - x0
    # soltou A: cai
    x0, y0 = xm2.pos(md)
    md.run(40)
    r["queda"] = xm2.pos(md)[1] - y0
    r["anim_solto"] = md.r32(P + 0x44)
    return r


def raio(md):
    """Até onde o raio chega, em px de tela, pela borda do corte (sonda) ou da lista."""
    out = {}
    for cena in (0, 19, 35):
        xm2.com_xmen(md, xm2.CYCLOPS, cena)
        md.run(60)
        for nome, dirs in (("reto", []), ("cima", ["UP"]), ("diagonal", ["UP", "RIGHT"])):
            md.run(20, "A")
            md.run(2, "A", *dirs)
            md.run(1, *dirs)
            alcance = None
            for _ in range(14):
                md.run(1)
                if not md.r8(P + 0xE0):
                    continue
                rec = md.r32(P + 0xD0)                      # registro do nível (instância +$14)
                ox = s16(md.r16(P + 0xD4))                   # origem na tela (Cyclops_StartBeam)
                oy = s16(md.r16(P + 0xD6))
                cx, cy = md.r16(P + 0xBC + 0x1C), md.r16(P + 0xBC + 0x1E)
                comp = md.r8(rec + 0xD)
                if comp == 0xFF:
                    comp = md.r16(rec + 0xE)
                cx = comp if cx == 0xFFFF else cx
                cy = comp if cy == 0xFFFF else cy
                alcance = ox + cx if nome == "reto" else oy - cy
            out[f"{cena}_{nome}"] = alcance
            md.run(40)
    return out


SPR_RAM = 0xFFE226                  # tabela de sprites na RAM (80 x 8 bytes)
FLICK_NEW, FLICK_SPR = 0xFFE990, 0xFFE998   # [1] = 1º slot do raio; [3] = slot depois do último


def sprites_raio(md):
    a, b = md.r8(FLICK_NEW + 1), md.r8(FLICK_SPR + 3)
    out = []
    for i in range(a, b if a < b <= 80 else a):
        e = SPR_RAM + 8 * i
        out.append((md.r16(e + 6) - 128, md.r16(e) - 128, md.r8(e + 2) & 0xF, md.r16(e + 4)))
    return out


# px do olho (reto e diagonal: x; vertical: y) a partir dos quais só há o grupo do meio do original e as
# cópias dele (gerar_raio.py): reto 112, vertical 84/92, diagonal x >= 85. Antes disso o original abre o raio.
ALEM_DO_ORIGINAL = {0: 100, 1: 80, 2: 80, 3: 82, 4: 82}


def degraus(pecas, direcao, ox, oy):
    """Quantos valores diferentes no eixo cruzado tem a peça repetida mais 'espalhada', contando só o
    grupo do meio e as cópias dele (perto do olho o original abre o raio de propósito). Reto: y; vertical: x; diagonal: x+y ou x-y (as asas da diagonal são 2 por grupo)."""
    grupos = {}
    if direcao not in ALEM_DO_ORIGINAL:
        return 99
    for x, y, tam, attr in pecas:
        dx, dy = abs(x - ox), abs(y - oy)
        dist = dy if direcao in (1, 2) else dx
        if dist > ALEM_DO_ORIGINAL[direcao]:
            grupos.setdefault((tam, attr), []).append((x, y))
    pior = 1
    for pos in grupos.values():
        if direcao == 0:
            n = len({y for x, y in pos})
        elif direcao in (1, 2):
            n = len({x for x, y in pos})
        else:
            n = min(len({x + y for x, y in pos}), len({x - y for x, y in pos}))
        pior = max(pior, n)
    return pior


def raio_reto(md, rom):
    """Por nível (vida, carga) e jeito (parado/andando/pulando), em cada direção: maior número de
    degraus (valores do eixo cruzado de uma mesma peça repetida) e mais peças vistas num quadro."""
    romb = Path(rom).read_bytes()           # o registro está na ROM (md.r8 só lê a RAM)
    out = {}
    for nivel, (vida, carga) in enumerate(((0x100, 3), (0x100, 40), (0x800, 40))):
        for jeito in ("parado", "andando", "pulando"):
            dirs_lista = [("reto", []), ("cima", ["UP"]), ("diagonal", ["UP", "RIGHT"])]
            if jeito == "pulando":
                dirs_lista += [("baixo", ["DOWN"]), ("diag_baixo", ["DOWN", "RIGHT"])]
            for nome, dirs in dirs_lista:
                xm2.com_xmen(md, xm2.CYCLOPS, 19)
                md.run(40)
                anda = ["RIGHT"] if jeito == "andando" else []
                if jeito == "pulando":
                    md.run(6, "C")
                md.run(carga, "A", *anda)
                md.w16(P + xm2.O_VIDA, vida)        # nível: +1 com vida >= $701, +1 com medidor cheio
                md.run(2, "A", *dirs, *anda)
                md.run(1, *dirs, *anda)
                pior, maxn, recs, direcao, ponta = 1, 0, set(), None, 0
                for _ in range(14):
                    md.run(1, *anda)
                    if not md.r8(P + 0xE0):
                        continue
                    pc = sprites_raio(md)
                    rec = md.r32(P + 0xD0)
                    recs.add(rec)
                    direcao = romb[rec + 0xC]
                    maxn = max(maxn, len(pc))
                    ponta = max([ponta] + [x + 8 * ((t >> 2) + 1) for x, _, t, _ in pc])   # borda direita da última peça
                    pior = max(pior, degraus(pc, direcao, s16(md.r16(P + 0xD4)), s16(md.r16(P + 0xD6))))
                out[f"n{nivel}_{jeito}_{nome}"] = [pior, maxn, len(recs), direcao, ponta]
                md.run(30)
    return out


def cartas(md):
    out = {}
    for cena in (19, 35):
        xm2.com_xmen(md, xm2.GAMBIT, cena)
        md.run(60)
        md.run(10, "A")
        md.run(1)
        ult = None
        for _ in range(120):
            md.run(1)
            if md.r8(CARTA + 14) != 0xFF:
                ult = (md.r32(CARTA) >> 8) - md.r16(xm2.CAM_X)
        out[str(cena)] = ult
    return out


def espera_gambit(md):
    xm2.com_xmen(md, xm2.GAMBIT, 25)
    n = 0
    for _ in range(3600):
        md.run(1)
        n += md.r32(P + 0x44) == ANIM_ESPERA_GAMBIT
    return n


def medir(rom):
    md = xm2.abrir(rom)
    xm2.entrar(md)
    r = {
        "nc_parede": nc_teleporte(md, 2, (28, 14), ["RIGHT"], 30),
        "nc_teto": nc_teleporte(md, 2, (28, 14), ["UP"], 30),
        "nc_piso": nc_teleporte(md, 4, (45, 6), ["DOWN"], 9),
        "nc_preso": nc_teleporte(md, 2, None, ["UP"], 30),
        "nc_fora": nc_teleporte(md, 2, None, ["LEFT"], 30),
        "magneto": magneto(md, "A" if Path(rom) == xm2.ROM_ORIGINAL else "C"),
        "raio": raio(md),
        "raio_reto": raio_reto(md, rom),
        "cartas": cartas(md),
        "espera_gambit": espera_gambit(md),
    }
    return r


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--medir":
        print(json.dumps(medir(sys.argv[2])))
        return 0
    if len(sys.argv) > 2 and sys.argv[1] == "--medir-wide":     # raio no núcleo Wide (400 px)
        md = xm2.abrir_wide(sys.argv[2])
        xm2.entrar(md)
        print(json.dumps(raio_reto(md, sys.argv[2])))
        return 0
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    orig = json.loads(subprocess.run([sys.executable, __file__, "--medir", str(xm2.ROM_ORIGINAL)],
                                     capture_output=True, text=True, check=True, env=os.environ).stdout)
    wide = json.loads(subprocess.run([sys.executable, __file__, "--medir-wide", rom],
                                     capture_output=True, text=True, check=True, env=os.environ).stdout)
    mod = medir(rom)
    falhas = []

    def conf(cond, msg):
        print(("ok   " if cond else "FALHA ") + msg)
        if not cond:
            falhas.append(msg)

    def perto(a, b):                        # virar para o lado anda 1 px (4 com a aceleração do passo 7)
        return abs(a[0] - b[0]) <= 6 and a[1] == b[1]

    def mesma_vida(r):
        return r["vida"][0] == r["vida"][1] and r["vidas"][0] == r["vidas"][1]

    # Nightcrawler
    o, m = orig["nc_parede"], mod["nc_parede"]
    conf(o["para"][0] < 928 and m["para"][0] > 960 and not m["solido"] and m["no_chao"]
         # no caminho há um segmento de vida (+$200) e um inimigo (-$100): só não pode sair perdendo
         and m["vida"][1] >= m["vida"][0] and m["vidas"][0] == m["vidas"][1],
         f"NC atravessa a parede (x 928-959): original {o['de']}->{o['para']}, mod {m['de']}->{m['para']}")
    o, m = orig["nc_teto"], mod["nc_teto"]
    conf(o["para"][1] >= 448 and m["para"][1] <= 352 and not m["solido"] and m["no_chao"] and mesma_vida(m),
         f"NC atravessa o teto (bloco y 352-383) e fica em cima: original {o['para']}, mod {m['para']}")
    o, m = orig["nc_piso"], mod["nc_piso"]
    conf(o["para"][1] == o["de"][1] and m["para"][1] > m["de"][1] + 32 and not m["solido"] and m["no_chao"]
         and mesma_vida(m), f"NC atravessa o piso (y 224-255) para baixo: original {o['para']}, mod {m['para']}")
    m = mod["nc_preso"]
    conf(perto(m["para"], m["de"]) and not m["solido"] and mesma_vida(m),
         f"NC preso no bloco do teto volta ao chão seguro sem perder vida: {m}")
    m = mod["nc_fora"]
    conf(perto(m["para"], m["de"]) and not m["solido"] and mesma_vida(m),
         f"NC fora do mapa (esquerda) volta ao chão seguro sem perder vida: {m}")

    # Magneto
    o, m = orig["magneto"], mod["magneto"]
    conf(m["cima"][1] < -40 and m["baixo"][1] > 40 and m["direita"][0] > 40 and m["esquerda"][0] < -40
         and m["diagonal"][0] > 20 and m["diagonal"][1] < -20,
         f"Magneto voa nas direções (30 quadros): {[m[k] for k in ('cima', 'baixo', 'direita', 'esquerda', 'diagonal')]}"
         f" (original {[o[k] for k in ('cima', 'baixo', 'direita', 'esquerda', 'diagonal')]})")
    conf(abs(o["direita"][0]) < 8, f"original flutua sem andar (direita {o['direita']})")
    conf(set(m["tiro_estados"]) == set(TIRO_AR) and m["tiro_anim_ok"] and m["globo"] and m["depois_do_tiro"] > 30,
         f"Magneto: tiro no ar com os estados e animação do original e volta a voar: {m['tiro_estados']} "
         f"anim {m['tiro_anim_ok']} globo {m['globo']} depois {m['depois_do_tiro']} (original {o['tiro_estados']})")
    conf(m["queda"] > 40 and m["anim_solto"] == 0, f"Magneto cai ao soltar C: {m['queda']} px em 40 quadros")

    # Cyclops
    o, m = orig["raio"], mod["raio"]
    for k in m:
        if k.endswith("reto"):
            conf(m[k] is not None and m[k] >= VISTA_DIR - 8,
                 f"raio {k}: chega a x {m[k]} da tela (original {o[k]}; borda {VISTA_DIR})")
        else:
            conf(m[k] is not None and m[k] <= 8, f"raio {k}: chega a y {m[k]} da tela (original {o[k]}; topo 0)")
    conf(any(o[k] is not None and o[k] < VISTA_DIR - 60 for k in o if k.endswith("reto")),
         "original: o raio reto não cruzava a tela")
    o, m = orig["raio_reto"], mod["raio_reto"]
    for k in m:
        lim = 2 if m[k][3] in (3, 4) else 1
        conf(m[k][1] > 0 and m[k][0] <= lim,
             f"raio {k} sai reto: {m[k][0]} altura(s) por peça repetida, até {m[k][1]} peças "
             f"(original {o[k][0]}, {o[k][1]} peças)")
    for k in wide:
        lim = 2 if wide[k][3] in (3, 4) else 1
        conf(wide[k][1] > 0 and wide[k][0] <= lim,
             f"Wide: raio {k} sai reto: {wide[k][0]} altura(s) por peça repetida, até {wide[k][1]} peças")
    for nivel in range(3):
        retos = [m[k][4] for k in m if k.startswith(f"n{nivel}_") and k.endswith("_reto")]
        conf(min(retos) >= VISTA_DIR - 8, f"raio nível {nivel} reto cruza a tela: a ponta chega a x {retos}")

    # Gambit
    o, m = orig["cartas"], mod["cartas"]
    for k in m:
        conf(m[k] is not None and VISTA_DIR <= m[k] <= VISTA_DIR + 64,
             f"carta do Gambit ({k}) some só fora da vista: x {m[k]} (original {o[k]})")
    conf(orig["espera_gambit"] == 0 and mod["espera_gambit"] > 60,
         f"espera do Gambit em 60 s parado: original {orig['espera_gambit']} quadros, mod {mod['espera_gambit']}")

    print("PASSOU" if not falhas else f"FALHOU ({len(falhas)})")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
