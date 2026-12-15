"""Passo 2 (ajustes fáceis): mede por RAM cada ajuste na ROM dada e na original e compara.
Rodar: python teste_ajustes.py [ROM]. Sai 0 se passou, 1 se falhou.
`python teste_ajustes.py --medir ROM` só mede e imprime JSON (usado para a original, num
segundo processo: um MD por processo).

Medidas (todas por RAM; X-Men escolhido com xm2.com_xmen, objetos achados pelos registros de
nascimento; endereços no NOTAS.md, seção "Passo 2"):
- carga: VBlanks segurando A até o medidor (+$9E) chegar a $20 (Cyclops, Gambit; Nightcrawler
  de controle).
- pulo: altura em px segurando C em SavageC1 (céu aberto); em SentinelsD1 o teto corta o pulo
  na mesma altura do original e o jogador volta ao chão (não atravessa).
- dano: força do golpe (+$70, o que XPlayer_Attack passa ao TakeDamage) com B, cima+B e
  baixo+B; e a vida que um inimigo de verdade perde com a espada da Psylocke.
- regeneração: VBlanks entre dois ganhos do Wolverine a partir de $50, e a vida final.
- DNA: vida depois do DNA grande (de $200) e vida e vidas depois do DNA cheio (de $200).
- Tusk: vida ao nascer (BaniMazaB2).
- porta: quadros abertos de cada ciclo da porta elétrica da chave 1 (SentinelsD1).
"""
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P = xm2.P1
XPOWER, MONDO, TUSK = 0x117DAE, 0x117EB8, 0x05D03A          # classes (descritor no +0)
SENTINEL_DOOR, DOOR_ABERTA = 0x0DE9A0, 0x0DE71A              # classe; estado SentinelDoor_StateOpen
VOADOR = 0x1391FE                                            # inimigo voador do início de SentinelsD1
CHAVES = 0xFFC606                                            # g_SentinelsD1Flags: ponteiro p/ 15 words


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def carga(md, c):
    xm2.com_xmen(md, c, 2)
    md.run(30)
    v0 = md.r32(xm2.VBLANK)
    for _ in range(200):
        md.run(1, "A")
        if md.r16(P + 0x9E) >= 0x20:
            break
    n = md.r32(xm2.VBLANK) - v0
    md.run(20)
    return n


def pulo(md, c, cena):
    xm2.com_xmen(md, c, cena)
    md.run(60)
    y0 = xm2.pos(md)[1]
    ymin = y0
    for _ in range(120):
        md.run(1, "C")
        ymin = min(ymin, xm2.pos(md)[1])
    md.run(90)
    return y0 - ymin, xm2.pos(md)[1] - y0       # altura, onde parou em relação ao chão


def forca(md, c):
    xm2.com_xmen(md, c, 25)
    md.run(30)
    vs = set()
    for seq in (["B"], ["UP", "B"], ["DOWN", "B"]):
        for f in range(90):
            md.run(1, *(seq if f % 10 < 2 else []))
            vs.add(md.r8(P + 0x70))
        md.run(30)
    return sorted(vs - {0})


def golpe_psylocke(md):
    """Vida que o voador do início de SentinelsD1 perde por golpe de espada (vida posta em 100,
    preso na frente da Psylocke)."""
    xm2.com_xmen(md, xm2.PSYLOCKE, 2)
    md.run(150, "RIGHT")
    alvo = [p for p, k in xm2.objetos(md) if k == VOADOR]
    if not alvo:
        return []
    x0, y0 = xm2.pos(md)                    # o mais perto: o outro anda num piso de cima e não chega
    e = min(alvo, key=lambda p: abs((md.r32(p + 8) >> 8) - x0) + abs((md.r32(p + 12) >> 8) - y0))
    md.w16(e + 0x68, 100)
    danos = []
    for f in range(240):
        x, y = xm2.pos(md)
        md.write(e + 8, ((x + 24) << 8).to_bytes(4, "big"))
        md.write(e + 12, ((y - 24) << 8).to_bytes(4, "big"))
        h0 = md.r16(e + 0x68)
        md.run(1, *(["B"] if f % 20 < 3 else []))
        if md.r16(e + 0x68) != h0:
            danos.append(h0 - md.r16(e + 0x68))
    return danos


def regeneracao(md):
    xm2.com_xmen(md, xm2.WOLVERINE, 25)
    md.run(30)
    md.w16(P + 0x68, 0x50)
    md.w16(P + 0xC4, 0)                     # o próximo ganho vem já: mede o intervalo seguinte
    ganhos, h, v0 = [], 0x50, md.r32(xm2.VBLANK)
    for _ in range(2400):
        md.run(1)
        h1 = xm2.vida(md)
        if h1 != h:
            ganhos.append(md.r32(xm2.VBLANK) - v0)
            h = h1
    intervalo = ganhos[1] - ganhos[0] if len(ganhos) > 1 else None
    return intervalo, h


def dna_cheio(md):
    """Na Sibéria (logo depois de entrar): DNA de vida cheia em (4784, 776)."""
    xm2.teleporte(md, 4712, 560)
    md.w16(P + 0x68, 0x200)
    v0 = md.r16(xm2.P1_VIDAS)
    xm2.teleporte(md, 4784, 770, quadros=60)
    return {"cheio": xm2.vida(md), "vidas": md.r16(xm2.P1_VIDAS) - v0}


def dna_grande(md):
    """DNA grande de SentinelsD1 em (980, 411)."""
    xm2.com_xmen(md, xm2.BEAST, 2)
    xm2.teleporte(md, 920, 391, quadros=90)
    md.w16(P + 0x68, 0x200)
    md.w16(P + 0x6A, 0x100)                 # invencível: com a câmera nova um inimigo ali perto acerta depois da coleta
    xm2.teleporte(md, 980, 405, quadros=40)
    return xm2.vida(md)


def tusk(md):
    xm2.ir_para_cena(md, 19)                # BaniMazaB2; Tusk em (1712, 320)
    xm2.teleporte(md, 1600, 300, quadros=150)
    t = xm2.objetos(md, TUSK)
    return md.r16(t[0][0] + 0x68) if t else None


def porta(md):
    """Liga a chave 1 (bit 0 = painel destruído): a caixa em (240, 320) passa a atirar choques
    que grudam na parede da porta (400, 328) e a abrem. Mede os quadros abertos por ciclo."""
    xm2.ir_para_cena(md, 2)
    xm2.teleporte(md, 520, 300, quadros=120)
    md.run(60, "LEFT")                      # de frente para ela: a câmera nova mostra o lado do olhar
    chaves = md.r32(CHAVES) & 0xFFFFFF
    md.w16(chaves + 2, md.r16(chaves + 2) | 1)
    portas = [p for p, _ in xm2.objetos(md, SENTINEL_DOOR)]
    d = min(portas, key=lambda p: abs((md.r32(p + 8) >> 8) - 400))
    abertos, ini = [], None
    for f in range(1000):
        md.w16(P + 0x68, 0x900)
        md.run(1)
        a = md.r32(d + 0x5C) & 0xFFFFFF == DOOR_ABERTA
        if a and ini is None:
            ini = f
        if not a and ini is not None:
            abertos.append(f - ini)
            ini = None
    return abertos


def medir(rom):
    md = xm2.abrir(str(rom))
    xm2.entrar(md)
    m = {"dna": dna_cheio(md), "troca": md.r16(0xFFFE80) == 0x5850}
    m["dna"]["grande"] = dna_grande(md)
    m["carga"] = {xm2.NOME_XMEN[c]: carga(md, c) for c in (xm2.CYCLOPS, xm2.GAMBIT, xm2.NIGHTCRAWLER)}
    m["pulo"] = {xm2.NOME_XMEN[c]: pulo(md, c, 25) for c in (xm2.PSYLOCKE, xm2.GAMBIT, xm2.MAGNETO, xm2.BEAST)}
    m["pulo_teto"] = {xm2.NOME_XMEN[c]: pulo(md, c, 2) for c in (xm2.PSYLOCKE, xm2.GAMBIT, xm2.MAGNETO)}
    m["forca"] = {xm2.NOME_XMEN[c]: forca(md, c) for c in (xm2.BEAST, xm2.PSYLOCKE, xm2.WOLVERINE)}
    m["golpe_psylocke"] = golpe_psylocke(md)
    m["regen"] = regeneracao(md)
    m["tusk"] = tusk(md)
    m["porta"] = porta(md)
    return m


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    r = subprocess.run([sys.executable, __file__, "--medir", str(xm2.ROM_ORIGINAL)],
                       capture_output=True, text=True, env=os.environ)
    assert r.returncode == 0, f"medir original falhou: {r.stderr[-500:]}"
    o = json.loads(r.stdout.strip().splitlines()[-1])
    m = json.loads(json.dumps(medir(rom)))
    print("original:", json.dumps(o))
    print("mod:     ", json.dumps(m))
    erros = []

    def conf(ok, msg):
        if not ok:
            erros.append(msg)

    # carga: Cyclops e Gambit pela metade do tempo; Nightcrawler igual
    for n in ("Cyclops", "Gambit"):
        conf(m["carga"][n] * 2 <= o["carga"][n] + 1, f"carga {n}: {o['carga'][n]} -> {m['carga'][n]}")
    conf(m["carga"]["Nightcrawler"] == o["carga"]["Nightcrawler"], "carga do Nightcrawler mudou")
    # pulo: +20% ou mais em céu aberto; Beast igual; no teto, mesma altura e volta ao chão
    for n in ("Psylocke", "Gambit", "Magneto"):
        conf(m["pulo"][n][0] >= o["pulo"][n][0] * 1.2, f"pulo {n}: {o['pulo'][n][0]} -> {m['pulo'][n][0]} px")
        conf(m["pulo_teto"][n][0] == o["pulo_teto"][n][0], f"teto {n}: {o['pulo_teto'][n][0]} -> {m['pulo_teto'][n][0]}")
        conf(m["pulo_teto"][n][1] == 0 and m["pulo"][n][1] == 0, f"{n} não voltou ao chão: {m['pulo_teto'][n]}")
    conf(m["pulo"]["Beast"] == o["pulo"]["Beast"], "pulo do Beast mudou")
    # dano: Beast dobrado, Psylocke 2 -> 3, Wolverine igual; golpe real da Psylocke maior
    conf(m["forca"]["Beast"] == [2 * v for v in o["forca"]["Beast"]], f"força Beast {o['forca']['Beast']} -> {m['forca']['Beast']}")
    conf(max(m["forca"]["Psylocke"]) > max(o["forca"]["Psylocke"]), f"força Psylocke {o['forca']['Psylocke']} -> {m['forca']['Psylocke']}")
    conf(m["forca"]["Wolverine"] == o["forca"]["Wolverine"], "força do Wolverine mudou")
    gp_o = Counter(o["golpe_psylocke"]).most_common(1)
    gp_m = Counter(m["golpe_psylocke"]).most_common(1)
    conf(gp_o and gp_m and gp_m[0][0] > gp_o[0][0], f"golpe real da Psylocke {o['golpe_psylocke']} -> {m['golpe_psylocke']}")
    # regeneração 4x, mesmo teto
    conf(m["regen"][0] is not None and abs(m["regen"][0] * 4 - o["regen"][0]) <= 8, f"regeneração {o['regen']} -> {m['regen']}")
    conf(m["regen"][1] == o["regen"][1] == 0x300, f"teto da regeneração {o['regen'][1]:#x} -> {m['regen'][1]:#x}")
    # DNA
    conf(o["dna"]["grande"] == 0x500 and m["dna"]["grande"] == 0x600, f"DNA grande {o['dna']['grande']:#x} -> {m['dna']['grande']:#x}")
    # sem vidas (troca dinâmica, passo 5) o DNA cheio revive um X-Men em vez de dar vida: teste_troca.py
    mais = 0 if m["troca"] else 1
    conf(m["dna"]["cheio"] == 0x900 and m["dna"]["vidas"] == o["dna"]["vidas"] + mais, f"DNA cheio {o['dna']} -> {m['dna']}")
    # Tusk com metade da vida
    conf(o["tusk"] and m["tusk"] * 2 == o["tusk"], f"Tusk {o['tusk']} -> {m['tusk']}")
    # porta: cada abertura mais longa (2,5x ou mais) e ainda fecha entre os choques
    conf(o["porta"] and m["porta"] and min(m["porta"]) >= 2.5 * max(o["porta"]), f"porta {o['porta']} -> {m['porta']}")
    conf(len(m["porta"]) >= 4, f"porta não fecha entre os choques: {m['porta']}")
    assert not erros, "; ".join(erros)
    print("OK ajustes do passo 2")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--medir":
        print(json.dumps(medir(sys.argv[2])))
        sys.exit(0)
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
