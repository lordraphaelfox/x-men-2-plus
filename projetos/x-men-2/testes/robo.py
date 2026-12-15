"""Robô dos testes: joga um chefe, uma porta ou o fim do jogo até a fase acabar, em 1P ou 2P.

Corre até o inimigo de mais vida, bate e pula ao acaso (semente fixa). Pela RAM só encurta: repõe a vida dos
jogadores e baixa a dos inimigos; mortes forçadas matam todos em campo ao mesmo tempo. Quem acaba a fase é o jogo.
"""
import random

import xm2

P1, P2 = xm2.P1, xm2.P2
A5 = 0xFF0200
XP_VIDA, XP_ABERTA = 0xFFFE82, 0xFFFEA5
SPAWN, TRAVA_CLONE, CLONES = A5 - 0x38DC, A5 - 0x3B08, A5 - 0x3C40    # g_SpawnRecs, g_SceneVar3B08, g_CloneWaveKills
CLONES_GARRA = A5 - 0x3C3C                                           # g_CloneMakerKills (2 = começa a torre)
GOLPES_PORTA, CLASSE_PORTA = A5 - 0x3C34, 0x0AC3B2                   # g_PerimeterDoorHits
CAMERA = 0xFFCC4A


def em_campo(md, p=P1):
    return md.r16(p + 4) & 0xC000 == 0x8000 and 0 < md.r16(p + 0x68) < 0x8000


def vivos(md):
    return [p for p in (P1, P2) if em_campo(md, p)]


def por_em(md, x, y, p=P1):
    md.write(p + 8, (x << 8).to_bytes(4, "big"))
    md.write(p + 12, (y << 8).to_bytes(4, "big"))


def camera_em(md, x, y):
    c = md.r32(CAMERA) & 0xFFFFFF
    md.w16(c + 0x30, max(0, x - 160))
    md.w16(c + 0x32, max(0, y - 140))


def mata_todos(md):
    for p in vivos(md):
        md.w16(p + 0x68, 0)
        md.write(p + 0x5C, (0x1F0334).to_bytes(4, "big"))
        md.w16(p + 0x6C, 0)


def cura(md):
    for p in vivos(md):
        md.w16(p + 0x68, 0x700)
    for i in range(7):
        if md.r16(XP_VIDA + 2 * i) == 0:
            md.w16(XP_VIDA + 2 * i, 0x700)


def entra_2p(md):
    md.press_until(lambda m: m.r8(XP_ABERTA) == 1, "2:START", 600)
    md.run(10)
    md.run(2, "2:B")
    md.run(200)
    assert em_campo(md, P2), "o 2P não entrou"


def luta(md, cena, dois=False, semente=1, quadros=14000, morte=0, morte_no_fim=False):
    """Joga a cena até ela acabar. morte = de quantos em quantos quadros morrem todos em campo; morte_no_fim =
    morrem quando a contagem de saída começa. Devolve (cena seguinte ou None, mortes, clones mortos)."""
    r = random.Random(semente * 7 + cena)
    torre = False                # cena 43: depois do BroodBoss e dos 2 clones da garra
    xm2.ir_para_cena(md, cena)
    md.run(60)
    botoes, resta, mortes, saindo, objs, visita = {}, {P1: 0, P2: 0}, 0, False, [], 0
    for f in range(quadros):
        if md.r16(xm2.CENA) != cena:
            return md.r16(xm2.CENA), mortes, md.r16(CLONES)
        if f % 5 == 0:
            objs = xm2.objetos(md)
        fim, aberta = md.r16(xm2.CENA_FIM), md.r8(XP_ABERTA)
        inim = [(md.r16(p + 0x68), p) for p, _ in objs if 0 < md.r16(p + 0x68) < 0x400]
        alvo = max(inim)[1] if inim else None
        if f > 600:
            for h, p in inim:
                if h > 3:
                    md.w16(p + 0x68, 3)
        if cena == 43 and not torre:
            torre = f > 2000 and md.r16(CLONES_GARRA) >= 2
        if torre and not fim and not aberta and not md.r16(TRAVA_CLONE) & 1 and f - visita > 400 and vivos(md):
            falta = clones_vivos(md)
            if falta:            # leva os jogadores ao próximo clone que espera; entrar e lutar é com o jogo
                x, y = falta[f % len(falta)]
                md.run(8)
                md.run(8, "C", "2:C")
                for p in vivos(md):
                    por_em(md, x + (50 if p == P1 else -50), y - 60, p)
                camera_em(md, x, y)
                md.run(60)
            visita = f
        ap = []
        for p, pre in ((P1, ""), (P2, "2:")):
            if p == P2 and not dois:
                continue
            if aberta:
                ap += [pre + "B"] if f % 30 < 2 else []
                continue
            if resta[p] <= 0:
                resta[p], b = r.randint(3, 24), []
                if cena == 43 and not torre and f > 8000:
                    b = ["LEFT"]             # a garra espera todos à esquerda de x $71E
                elif alvo and r.random() < .8:
                    (ax, ay), (x, y) = xm2.pos(md, alvo), xm2.pos(md, p)
                    if abs(ax - x) > 36:
                        b.append("RIGHT" if ax > x else "LEFT")
                    if ay < y - 50 and r.random() < .7:
                        b.append("C")
                else:
                    b.append(r.choice(["LEFT", "RIGHT"]))
                if r.random() < .6:
                    b.append("B")
                if r.random() < .3 and "C" not in b:
                    b.append("C")
                botoes[p] = b
            resta[p] -= 1
            ap += [pre + x for x in botoes[p]]
        if f % 10 == 0 and not fim:
            cura(md)
        if (morte and not fim and not aberta and f % morte == morte - 1) or (morte_no_fim and fim and not saindo):
            mata_todos(md)
            mortes += 1
        saindo = bool(fim)
        md.run(1, *ap)
    return None, mortes, md.r16(CLONES)


def clones_vivos(md):
    """Cena 43: lugares dos 7 clones da torre (registros de nascimento 55-61) ainda por vencer."""
    reg = md.r32(SPAWN) & 0xFFFFFF
    return [(md.r16(reg + 14 * i + 6), md.r16(reg + 14 * i + 8)) for i in range(55, 62)
            if md.r8(reg + 14 * i + 4) not in (0, 4)]


def porta(md, cena, x, y, dois=False, morte=0, quadros=6000, semente=1):
    """SavageA2/A3: bate na porta de perímetro até ela quebrar e fica na abertura. Devolve a cena seguinte."""
    xm2.com_xmen(md, xm2.CYCLOPS if md.r8(xm2.P1_CHAR + 1) == xm2.BEAST else xm2.BEAST, cena)
    md.run(60)
    md.run(4, "C", "2:C")
    camera_em(md, x, y)
    por_em(md, x, y)
    if dois:
        por_em(md, x - 20, y, P2)
    md.run(60)
    r, passo = random.Random(semente * 7 + cena), {}
    for f in range(quadros):
        if md.r16(xm2.CENA) != cena:
            return md.r16(xm2.CENA)
        if md.r8(XP_ABERTA):
            md.run(1, *(("B", "2:B") if f % 30 < 2 else ()))
            continue
        if morte and f % morte == morte - 1:
            mata_todos(md)
        cura(md)
        po = xm2.objetos(md, CLASSE_PORTA)
        px = xm2.pos(md, po[0][0])[0] if po else x + 100
        b = []
        quebrada = md.r16(GOLPES_PORTA) >= 11
        for p, pre in ((P1, ""), (P2, "2:"))[:2 if dois else 1]:
            if f % 60 == 0:                          # em volta da porta, para acertar os 9 blocos dela
                passo[p] = r.randint(-56, 56)
            dx = px + (0 if quebrada else passo.get(p, 0)) - xm2.pos(md, p)[0]
            if abs(dx) > 6:
                b.append(pre + ("RIGHT" if dx > 0 else "LEFT"))
            elif not quebrada and f % 20 < 3:
                b.append(pre + r.choice(["LEFT", "RIGHT"]))
            if not quebrada and f % 24 < 3:
                b.append(pre + "B")
            if not quebrada and f % 90 < 12:
                b.append(pre + "C")
        md.run(1, *b)
    return None
