"""Nada tranca o progresso: o bug da v0.9 (chefe da Sentinela) e o que a varredura das fases achou.

Cada caso monta a situação pela RAM e confere pela RAM. Tabela dos portões e chefes no NOTAS.md ("Portões e
trancas"). Todos falham na v0.9 (menos os marcados "guarda") e passam na ROM corrigida:
- cena6: do zero, o X-Men morre na arena, o chefe cai e quem voltou sobe pelo elevador com a câmera junto.
- mortes_a/mortes_b: nas 23 fases, morre o único em campo: a câmera continua ligada e atrás de quem voltou
  e o jogo não congela (na v0.9 congelava em cima do elevador da SentinelsB1).
- timers: cada morte devolve o timer do objeto (são 30 na fase).
- queda: morre caindo no começo da CloneA2, sem ter pisado em chão nenhum: volta e cai.
- bigbio: morre lutando com o BigBio (SpaceB1): a fase não pula para a seguinte.
- falha7/falha37: a fase que o próprio jogo encerra matando todos recomeça.
- nc_vista: o Nightcrawler teleporta para onde a câmera presa da arena não chega (BroodBoss): volta em 1 s.
- nc_bolsao: vai parar num bolsão fechado do mapa (BaniMazaA1): volta.
- nc_mapa (guarda): vai parar em pé num chão fora do mapa (CloneA1): volta e não é devolvido para lá.
- nc_troca: com o Nightcrawler entre o teleporte e o pouso a fileira não abre.
- queda_2p: o P2 caindo para fora da tela (a queda trava a câmera em y): a fileira não abre
  (na v0.9 só o núcleo normal abria).
- tusk: o 2P sai com o P1 já na plataforma do Tusk: a luta começa (na v0.9 esperava para sempre).
- portao_ar: sozinho e no ar, o portão do BigAcolyte só fecha quando ele pisa.
- barreiras, barreiras_2p: SentinelsB2, quem está do lado de lá sem ter passado na altura da barreira (pelo piso,
  com o Nightcrawler) e volta: na v0.9 e na v0.10 ela fechava na volta e trancava o caminho.
- mergulho: a câmera desce durante o mergulho baixo do Deathbird (defeito do jogo original): na v0.10 ele subia
  para sempre e a fase não acabava.
- escaladores: quem escala entra no lugar do Cyclops ou do Gambit mortos, e o contrário com o morto na parede: na
  v0.10 o Beast podia ir parar fora do mapa.
- vence37 (passa na v0.9, falha na v0.10): vencer o Deathbird e morrer até a cena acabar passa de fase.
- exodus, savagebio, deathbird, final (_1p/_2p), portas (_1p/_2p), *_morre (guarda): o robô (robo.py) leva cada
  chefe, as portas da SavageA2/A3 e o fim do jogo até a fase seguinte, matando todos em campo durante a luta.
- portao_fecha (guarda): com o jogador no chão da arena, os portões continuam fechando.
Rodar: python teste_progresso.py [ROM]. Cada caso num processo, nos dois núcleos. Sai 0 se passou.
Um caso só: python teste_progresso.py ROM CASO n|w
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import robo  # noqa: E402
import xm2  # noqa: E402

P1, P2 = xm2.P1, xm2.P2
CAM_ATIVA, CAMERA = 0xFFC970, 0xFFCC4A
XP_VIDA, XP_PEND, XP_ABERTA = 0xFFFE82, 0xFFFEA2, 0xFFFEA5
TIMERS = 0xFFF118                       # 30 x $16; estado $FFFD = livre
NC_VIGIA, NC_ARMADA = 0xE0, 0x5A
FALHAS = []


def conf(ok, msg):
    print(("ok    " if ok else "FALHA ") + msg)
    if not ok:
        FALHAS.append(msg)


def camera(md):
    return md.r32(CAMERA) & 0xFFFFFF


def olha(md, alvo_x, p=P1):
    """Vira o jogador para alvo_x: a vista mostra o lado do olhar, e o que fica longe atrás dele não está ativo
    (no original também: correndo, o herói fica a 96 px da borda de trás)."""
    b = md.r8(p + 0x2E)
    md.w8(p + 0x2E, b | 0x10 if alvo_x < xm2.pos(md, p)[0] else b & ~0x10)


def por_em(md, x, y, p=P1):
    """Posição do jogador e da câmera juntas, no ar."""
    md.write(p + 8, (x << 8).to_bytes(4, "big"))
    md.write(p + 12, (y << 8).to_bytes(4, "big"))
    if p == P1:
        md.w16(camera(md) + 0x30, max(0, x - 160))
        md.w16(camera(md) + 0x32, max(0, y - 140))


def em_campo(md, p=P1):
    return md.r16(p + 4) & 0xC000 == 0x8000 and 0 < md.r16(p + 0x68) < 0x8000


def mata(md, p=P1, quadros=400):
    md.w16(p + 0x68, 0)
    md.write(p + 0x5C, (0x1F0334).to_bytes(4, "big"))
    md.w16(p + 0x6C, 0)
    for _ in range(quadros):
        md.run(1)
        if md.r8(XP_PEND) or md.r8(XP_ABERTA):
            return True
    return False


def volta(md):
    """Confirma o primeiro rosto da fileira de quem morreu."""
    for _ in range(90):
        if md.r8(XP_ABERTA) == 1:
            break
        md.run(1)
    md.run(5)
    md.run(2, "B")
    md.run(3)


def anda_jogo(md, quadros=60):
    """O laço da fase anda? (congelado = não)"""
    a = md.r16(xm2.QUADRO_FASE)
    md.run(quadros)
    return (md.r16(xm2.QUADRO_FASE) - a) & 0xFFFF > quadros // 4


def segue(md, p=P1):
    """A câmera está ligada e a vista contém o jogador."""
    cx, cy = xm2._s16(md.r16(xm2.CAM_X)), xm2._s16(md.r16(xm2.CAM_Y))
    x, y = xm2.pos(md, p)
    return md.r8(CAM_ATIVA) != 0 and -48 <= x - cx <= 368 and -32 <= y - cy <= 300


# ---------------------------------------------------------------------------
def cena6(md):
    """SentinelsA1: elevador, arena, morte, fim do chefe (pela RAM) e os dois elevadores até a saída."""
    HOLO, INF, SUP = 0xFF4948, 0xFF4886, 0xFF47C4
    xm2.com_xmen(md, xm2.WOLVERINE, 6)
    trava = lambda: md.r16(camera(md) + 0x4A) & 3

    def ir(x, pronto=None, n=80):
        for i in range(n):
            dx = x - xm2.pos(md)[0]
            if pronto() if pronto else abs(dx) <= 10:
                return True
            lado = "RIGHT" if dx > 0 else "LEFT"
            md.run(8, *([lado] if abs(dx) > 10 else []))
            if i % 6 == 5 and abs(dx) > 10:
                md.run(14, "C", lado)
            if em_campo(md):
                md.w16(P1 + 0x68, 0x700)
        return False

    def espera(y, cmp):
        for _ in range(60):
            md.run(20)
            if cmp(xm2.pos(md, INF)[1], y):
                return True
        return False

    md.run(60)
    ir(150)
    conf(espera(730, int.__ge__), "cena 6: o elevador de baixo desce com ele")
    conf(ir(520, trava), "cena 6: a arena trava com ele dentro")
    md.run(90)
    conf(mata(md), "cena 6: morreu na arena")
    volta(md)
    md.run(90)
    md.write(HOLO + 0x5C, (0x0E9D3A).to_bytes(4, "big"))    # Hologram_OpenExit: o chefe caiu
    for _ in range(40):
        md.run(10)
        if not trava():
            break
    md.write(HOLO + 0x5C, (0x0E9F84).to_bytes(4, "big"))    # Hologram_WaitLowerLiftBoarded2
    ir(150, n=120)
    md.run(60)
    conf(segue(md), f"cena 6: a câmera segue quem voltou até o elevador: jogador {xm2.pos(md)}, "
                    f"câmera {md.r16(xm2.CAM_X), md.r16(xm2.CAM_Y)}")
    espera(390, int.__le__)
    md.run(60)
    conf(segue(md), f"cena 6: e sobe com ele: jogador {xm2.pos(md)}, câmera "
                    f"{md.r16(xm2.CAM_X), md.r16(xm2.CAM_Y)}")
    ir(336)
    for _ in range(80):
        md.run(20)
        if md.r16(xm2.CENA) != 6:
            break
    conf(md.r16(xm2.CENA) == 7, f"cena 6: o elevador de cima acaba a fase (cena {md.r16(xm2.CENA)})")


def mortes(md, cenas):
    for cena in cenas:
        nome = xm2.FASES[cena]
        if cena:
            xm2.ir_para_cena(md, cena)
        md.run(700 if cena == 9 else 150)   # a AvalonB1 abre com a câmera de roteiro
        mata(md)
        volta(md)
        md.run(90)
        vivo = anda_jogo(md)
        conf(vivo, f"{nome}: o jogo não congela depois da morte")
        if not vivo:
            return
        alvo = md.r32(camera(md) + 0x24) & 0xFFFFFF
        conf(md.r8(CAM_ATIVA) != 0 and alvo in (0, P1) and em_campo(md),
             f"{nome}: câmera ligada ({md.r8(CAM_ATIVA)}) e atrás de quem voltou")


def timers(md):
    livres = lambda: sum(md.r16(TIMERS + 0x16 * i) == 0xFFFD for i in range(30))
    md.run(60)
    antes = livres()
    for _ in range(8):
        for i in range(7):
            md.w16(XP_VIDA + 2 * i, 0x700)
        mata(md)
        volta(md)
        md.run(90)
    md.run(120)
    conf(antes - livres() <= 4, f"8 mortes na Sibéria não gastam os timers: livres {antes} -> {livres()}")


def queda(md):
    xm2.ir_para_cena(md, 41)
    md.run(120)
    conf(md.r32(P1 + 0x94) == 0, "CloneA2: ainda sem ponto seguro (caindo)")
    mata(md)
    volta(md)
    md.run(600)
    conf(md.r32(P1 + 0x94) != 0 and xm2.pos(md)[1] > 1000,
         f"CloneA2: quem morreu caindo volta e chega ao chão: {xm2.pos(md)}")


def bigbio(md):
    xm2.ir_para_cena(md, 35)
    md.run(60)
    md.run(4, "C")
    por_em(md, 600, 216)
    olha(md, 400)                                    # quem chega vem da direita
    md.run(120)
    conf(any(c == 0x123684 for _, c in xm2.objetos(md)), "SpaceB1: o BigBio está em campo")
    conf(em_campo(md), "SpaceB1: o jogador também")
    mata(md)
    md.run(60)
    volta(md)
    md.run(200)
    conf(md.r16(xm2.CENA) == 35 and em_campo(md), f"morrer no BigBio não pula a fase: cena {md.r16(xm2.CENA)}")


def falha(md, cena, dois=False):
    """O jogo mata todos: contagem da fuga em 0 (SentinelsB2_FrameHook $0F47AE) ou elevador no fundo
    (SpaceA1_CamUpdate $10B840)."""
    if dois:
        robo.entra_2p(md)
    xm2.ir_para_cena(md, cena)
    md.run(90)
    if cena == 7:
        md.w16(0xFFC6FE, 2)                          # g_SceneVar3B02: contagem
    else:
        e = md.r32(0xFFC63C) & 0xFFFFFF              # g_Elevator: +4 altura, +$10/+$11 topo/parado
        md.w16(e + 0x10, 0)
        md.write(e + 4, (0xFFFF0000).to_bytes(4, "big"))
    q = md.r16(xm2.QUADRO_FASE)
    for i in range(1500):
        # B só depois de a derrota começar: o golpe do Gambit acerta o botão do elevador ($10B6BE) e ele sobe
        md.run(1, *(("B",) if i > 60 and i % 40 < 3 else ()))
        if md.r16(xm2.CENA) != cena or md.r16(xm2.QUADRO_FASE) < q:
            break
        q = md.r16(xm2.QUADRO_FASE)
    else:
        conf(False, f"{xm2.FASES[cena]}: o jogo matou todos e a fase não acabou")
    md.run(400)
    conf(md.r16(xm2.CENA) == cena and em_campo(md) and (not dois or em_campo(md, P2)),
         f"{xm2.FASES[cena]}: o jogo matou todos, a fase recomeça (cena {md.r16(xm2.CENA)})")


def barreiras(md, dois=False):
    """SentinelsB2: 4 barreiras fecham atrás de quem passa. Quem chega ao outro lado sem ter estado na altura
    delas (Nightcrawler pelo piso) e volta não pode ficar trancado do lado do começo."""
    if dois:
        robo.entra_2p(md)

    def vai(x, y):
        for _ in range(3):                           # parado no chão a posição não pega: repete
            md.run(8)
            md.run(6, "C", "2:C")
            for k, p in enumerate((P1, P2)[:2 if dois else 1]):
                robo.por_em(md, x + 12 * k, y, p)
                olha(md, bx, p)
            robo.camera_em(md, x, y)
            md.run(90)
            if abs(xm2.pos(md)[0] - x) < 60:
                return
    for bx, antes, depois in ((2096, (2250, 150), (2000, 150)), (1360, (1500, 440), (1200, 440)),
                              (399, (560, 696), (310, 696)), (1968, (1800, 950), (2200, 950))):
        xm2.ir_para_cena(md, 7)
        md.run(60)
        vai(*depois)
        b = [p for p, c in xm2.objetos(md, 0x0DCAAA) if xm2.pos(md, p)[0] == bx]
        fechou = bool(b) and md.r8(b[0] + 0x96)
        conf(fechou, f"barreira x {bx}: fecha atrás de quem já passou")
        if fechou:
            continue
        vai(*antes)
        conf(not md.r8(b[0] + 0x96), f"barreira x {bx}: não tranca quem voltou para o lado do começo")


def vence37(md):
    """SpaceA1: venceu (a cena está acabando e o elevador não bateu no fundo) e morreu na contagem."""
    xm2.ir_para_cena(md, 37)
    md.run(90)
    md.w16(xm2.CENA_FIM, 240)
    robo.mata_todos(md)
    md.run_until(lambda m: m.r16(xm2.CENA) != 37 or m.r16(xm2.QUADRO_FASE) < 80, 1500)
    md.run(300)
    conf(md.r16(xm2.CENA) == 39, f"SpaceA1: vencer e morrer na saída passa de fase (cena {md.r16(xm2.CENA)})")


def mergulho(md):
    """Deathbird: a câmera desce 40 px durante o mergulho baixo. Ele tem de voltar à tela e atacar de novo."""
    xm2.ir_para_cena(md, 37)
    md.run(90)
    CHEFE, ESCOLHE, MERGULHA = 0x111162, 0x112A2E, 0x112D1E
    b = xm2.objetos(md, CHEFE)[0][0]
    md.write(b + 0x5C, ESCOLHE.to_bytes(4, "big"))       # sai da fase dos zangões
    md.w16(b + 0x6E, 0)
    ida = None
    for f in range(9000):
        if f % 10 == 0:
            md.w16(P1 + 0x68, 0x700)
        e = md.r32(b + 0x5C)
        if ida is None and e == MERGULHA:
            md.write(b + 12, (md.r32(b + 12) - (40 << 8) & 0xFFFFFFFF).to_bytes(4, "big"))
            ida = f
        if ida is not None and f > ida + 10 and e == ESCOLHE:
            conf(True, f"Deathbird volta do mergulho ({f - ida} quadros)")
            return
        if ida is not None and f > ida + 1500:
            break
        md.run(1)
    conf(False, f"Deathbird mergulhou ({ida}) e não voltou: x {xm2._s16(md.r16(b + 9))}")


def escolhe(md, c):
    """Na fileira de quem morreu, põe o cursor no X-Men c e confirma."""
    for _ in range(90):
        if md.r8(XP_ABERTA) == 1:
            break
        md.run(1)
    md.run(5)
    for _ in range(8):
        if md.r8(0xFFFEA6) == c:
            break
        md.run(2, "RIGHT")
        md.run(6)
    md.run(2, "B")


def escaladores(md):
    """Quem escala (Beast, Wolverine, Psylocke, Nightcrawler) entra no lugar de quem não escala, e o contrário
    com o morto agarrado na parede: entra perto de onde o outro morreu e anda."""
    escala = (xm2.BEAST, xm2.WOLVERINE, xm2.PSYLOCKE, xm2.NIGHTCRAWLER)
    outros = (xm2.CYCLOPS, xm2.GAMBIT)

    def entra(de, para, onde, parede):
        mata(md)
        escolhe(md, para)
        longe = 0
        for i in range(240):
            md.run(1, *(["LEFT"] if 100 < i < 140 else ["RIGHT"] if i < 4 or i > 180 else []))
            x, y = (xm2._s16(v & 0xFFFF) for v in xm2.pos(md))
            longe = max(longe, abs(x - onde[0]), abs(y - onde[1]))
        conf(md.r8(xm2.P1_CHAR) == para and em_campo(md) and longe < 330 and md.r32(P1 + 0x76) | md.r16(P1 + 0xC0) & 3
             and segue(md),
             f"{de} morre {'na parede' if parede else 'no chão'}, entra {para}: longe {longe} px, agora {xm2.pos(md)}")

    for de in outros:
        for para in escala:
            xm2.com_xmen(md, de, 37)
            md.run(150)
            md.w16(P1 + 0xC0, 0x3F)                  # no Cyclops e no Gambit não é modo de escalada
            entra(de, para, xm2.pos(md), False)
    for de in (xm2.BEAST,):                          # agarra sozinho ao pular contra a parede
        for para in outros:
            xm2.com_xmen(md, de, 37)
            md.run(150)
            md.run_until(lambda m: m.r16(P1 + 4) & 0x100 or xm2.pos(m)[0] > 400, 400, "RIGHT")
            onde = None
            for _ in range(5):
                md.run(6)
                for _ in range(40):
                    md.run(1, "RIGHT", "C")
                    if md.r16(P1 + 0xC0) & 3:
                        onde = xm2.pos(md)
                        break
                if onde:
                    break
            conf(onde is not None and md.r16(P1 + 0xC0) & 3, f"{de} agarra a parede ({onde})")
            md.run(5)
            entra(de, para, onde or xm2.pos(md), True)


def ate_o_fim(md, cena, segue_em, dois, quadros=14000, **kw):
    """O robô leva a luta até a fase seguinte, com a morte de todos em campo no meio. Até 3 tentativas: o robô é
    ao acaso; trancado de verdade, falha nas 3."""
    if dois:
        robo.entra_2p(md)
    for semente in (1, 2, 3):
        foi, mortes, clones = robo.luta(md, cena, dois, semente, quadros, **kw)
        if foi is not None:
            break
        md.run(250)
        for _ in range(4):                           # o tempo acabou no meio de uma morte: a fileira para o jogo
            if md.r8(XP_ABERTA):
                md.run(2, "B", "2:B")
            md.run(60)
    nome = f"{xm2.FASES[cena]} {'2P' if dois else '1P'}"
    conf(foi == segue_em, f"{nome}: acaba e segue para a cena {segue_em} ({foi}), {mortes} mortes, {clones} clones")
    if foi is None:
        return
    if cena == 43:                                   # FinalText, créditos e volta ao começo
        u = [foi]
        for i in range(6000):
            md.run(1, *(("B",) if i % 60 < 3 and i > 200 else ()))
            if md.r16(xm2.CENA) != u[-1]:
                u.append(md.r16(xm2.CENA))
            if u[-1] in (0, 48):
                break
        conf(u[:2] == [44, 45] and u[-1] in (0, 48), f"{nome}: FinalText, créditos e começo: cenas {u}")
        return
    for i in range(2500):
        md.run(1, *(("B", "2:B") if i % 40 < 3 else ()))
        if md.r16(xm2.CENA) in xm2.FASES and 60 < md.r16(xm2.QUADRO_FASE) < 400 and i > 200:
            break
    conf(em_campo(md) and (not dois or em_campo(md, P2)) and md.r8(CAM_ATIVA) != 0,
         f"{nome}: na fase seguinte ({md.r16(xm2.CENA)}) com todos em campo e a câmera ligada")


def portas(md, dois):
    if dois:
        robo.entra_2p(md)
    for cena, x, y in ((29, 500, 200), (31, 1440, 130)):
        for semente in (1, 2, 3):                    # o robô é ao acaso; trancado de verdade, falha nas 3
            foi = robo.porta(md, cena, x, y, dois, morte=701, semente=semente)
            if foi is not None:
                break
            print(f"      (cena {cena}: tentativa {semente} do robô não acabou, golpes {md.r16(robo.GOLPES_PORTA)})")
        for i in range(2500):
            md.run(1, *(("B", "2:B") if i % 40 < 3 else ()))
            if md.r16(xm2.CENA) == cena + 2 and 60 < md.r16(xm2.QUADRO_FASE) < 400:
                break
        conf(foi is not None and md.r16(xm2.CENA) == cena + 2 and em_campo(md),
             f"{xm2.FASES[cena]} {'2P' if dois else '1P'}: porta quebrada com mortes no meio leva à {cena + 2}")


def teleporta(md, *dirs, carga=30):
    md.w16(P1 + 0x68, 0x500)
    md.run(carga, "A")
    md.run(3, "A", *dirs)
    md.run(3, *dirs)                                 # com o laço atrasado, 1 quadro se perde


def nc_solto(md, cena, x, y, inicio=None, seg=None):
    """Nightcrawler que acabou de teleportar (vigia armada) em (x, y): os lugares a que o teste ao acaso
    chegou sozinho. seg = já em pé naquele segmento. Devolve de onde saiu."""
    xm2.com_xmen(md, xm2.NIGHTCRAWLER, cena)
    md.run(60)
    if inicio:
        md.run(4, "C")
        por_em(md, *inicio)
        md.run(120)
    de = xm2.pos(md)
    teleporta(md, "UP")
    for _ in range(90):
        md.run(1)
        if md.r8(P1 + NC_VIGIA) == NC_ARMADA and md.r32(P1 + 0x5C) != 0x1A775E:
            break
    conf(md.r8(P1 + NC_VIGIA) == NC_ARMADA, f"{xm2.FASES[cena]}: teleportou, vigia armada")
    md.write(P1 + 8, ((x << 8) & 0xFFFFFFFF).to_bytes(4, "big"))
    md.write(P1 + 12, (y << 8).to_bytes(4, "big"))
    if seg:
        md.write(P1 + 0x76, seg[0].to_bytes(4, "big"))
        md.write(P1 + 0x72, (seg[1] << 8).to_bytes(4, "big"))
        md.w16(P1 + 4, 0x8000)
    return de


def nc_vista(md):
    """BroodBoss: o chão de cima da arena, que a câmera presa da luta não mostra."""
    de = nc_solto(md, 43, 2541, 1205)
    md.run(300)
    conf(xm2.pos(md)[1] > 1432, f"BroodBoss: fora da vista, volta para a arena {de}: {xm2.pos(md)}")


def nc_bolsao(md):
    """Bolsão com chão, à vista da câmera: só o mapa diz que dali não se sai (patch/bolsoes.inc)."""
    de = nc_solto(md, 21, 2544, 1856)
    md.run(400)
    x, y = xm2.pos(md)
    conf(not (76 <= x >> 5 <= 82 and 56 <= (y - 24) >> 5 <= 59), f"BaniMazaA1: sai do bolsão para {de}: {x, y}")


def nc_mapa(md):
    """Em pé num chão fora do mapa: o ponto seguro não pode virar esse chão."""
    de = nc_solto(md, 39, -13, 600, inicio=(40, 790), seg=(0xFFFFCE42, 283))
    md.run(300)
    x = xm2._s16(xm2.pos(md)[0] & 0xFFFF)
    conf(x >= 0, f"CloneA1: fora do mapa, volta para {de}: x {x}, y {xm2.pos(md)[1]}")


def nc_troca(md):
    xm2.com_xmen(md, xm2.NIGHTCRAWLER, 2)
    md.run(300)
    teleporta(md, "UP")
    for _ in range(90):
        md.run(1)
        if md.r8(P1 + NC_VIGIA) == NC_ARMADA and md.r32(P1 + 0x5C) == 0x1A775E:
            break
    conf(md.r8(P1 + NC_VIGIA) == NC_ARMADA, "SentinelsD1: no meio do teleporte")
    md.run(2, "Z")
    conf(md.r8(XP_ABERTA) == 0, "no meio do teleporte a fileira não abre")
    md.run(300)
    conf(xm2.escolher(md, xm2.BEAST), "depois do pouso a troca volta a funcionar")


def queda_2p(md):
    md.run(60)
    md.press_until(lambda m: m.r8(XP_ABERTA) == 1, "2:START", 600)
    md.run(10)
    md.run(2, "2:B")
    md.run(300)
    conf(em_campo(md, P2), "2P em campo")
    f = md.r16(P2 + 6)
    md.w16(P2 + 6, f | 0x80)
    md.run(2, "2:Z")
    conf(md.r8(XP_ABERTA) == 0, "o P2 caindo para fora da tela não abre a fileira")


def tusk(md):
    entra = lambda m: m.press_until(lambda k: k.r8(XP_ABERTA) == 1, "2:START", 600)
    xm2.ir_para_cena(md, 19)
    md.run(120)
    entra(md)
    md.run(10)
    md.run(2, "2:B")
    md.run(200)
    md.run(4, "C")
    por_em(md, 1700, 280)
    md.run(60)
    tk = [p for p, _ in xm2.objetos(md) if md.r32(p + 0x5C) in (0x5C324, 0x5C3C2, 0x5C3EE, 0x5C41A)]
    conf(bool(tk), f"BaniMazaB2: o Tusk espera os jogadores ({xm2.pos(md)})")
    if not tk:
        return
    tk = tk[0]
    seg = md.r32(tk + 0x94)                 # segmento da plataforma
    md.write(tk + 0x5C, (0x5C3EE).to_bytes(4, "big"))   # P1 na plataforma, espera o P2
    for i in range(7):                      # o P2 morre sem X-Men livre (ou REMOVE 2P)
        if i not in (md.r8(xm2.P1_CHAR),):
            md.w16(XP_VIDA + 2 * i, 0)
    mata(md, P2)
    luta = False
    for i in range(300):
        md.run(1)
        if em_campo(md):
            md.w16(P1 + 0x68, 0x700)
        if not md.r8(XP_ABERTA) and md.r16(P1 + 4) & 0x1000 == 0:
            md.write(P1 + 0x76, seg.to_bytes(4, "big"))
        if md.r32(tk + 0x5C) not in (0x5C324, 0x5C3EE, 0x5C3C2):
            luta = True
            break
    conf(luta, f"BaniMazaB2: sem o P2 a luta começa (estado {md.r32(tk + 0x5C):X})")


def portao_ar(md):
    xm2.ir_para_cena(md, 11)
    md.run(60)
    md.run(4, "C")
    por_em(md, 6560, 1000)
    md.run(90)
    tranca = lambda: md.r16(camera(md) + 0x4A) & 1
    conf(not tranca(), "AvalonB2: antes da arena o portão está aberto")
    md.run(4, "C")
    por_em(md, 6820, 940)
    no_ar = None
    for _ in range(120):
        md.run(1)
        if tranca():
            no_ar = bool(md.r16(P1 + 4) & 0x1000)
            break
    conf(no_ar is False, f"AvalonB2: o portão fecha só com ele no chão (no ar: {no_ar})")


def portao_fecha(md):
    """Guarda: hologramas/BigBio/BigAcolyte ainda fecham com o jogador dentro (o XClone e a garra da CloneA5
    foram percorridos jogando ao acaso, ver NOTAS)."""
    for cena, x, y in ((11, 6820, 1000), (35, 600, 216)):
        xm2.ir_para_cena(md, cena)
        md.run(60)
        md.run(4, "C")
        por_em(md, x, y)
        if cena == 35:
            olha(md, 400)
        md.run(120)
        conf(md.r16(camera(md) + 0x4A) & 1, f"{xm2.FASES[cena]}: a arena fecha com o jogador dentro")


FASES = list(xm2.FASES)
CASOS = {
    "cena6": cena6,
    "mortes_a": lambda md: mortes(md, FASES[:8]),
    "mortes_b": lambda md: mortes(md, FASES[8:16]),
    "mortes_c": lambda md: mortes(md, FASES[16:]),
    "timers": timers, "queda": queda, "bigbio": bigbio,
    "falha7": lambda md: falha(md, 7), "falha37": lambda md: falha(md, 37),
    "falha7_2p": lambda md: falha(md, 7, True), "falha37_2p": lambda md: falha(md, 37, True), "vence37": vence37,
    "mergulho": mergulho, "escaladores": escaladores, "barreiras": barreiras, "barreiras_2p": lambda md: barreiras(md, True),
    "portas_1p": lambda md: portas(md, False), "portas_2p": lambda md: portas(md, True),
    "nc_vista": nc_vista, "nc_bolsao": nc_bolsao, "nc_mapa": nc_mapa, "nc_troca": nc_troca,
    "queda_2p": queda_2p, "tusk": tusk, "portao_ar": portao_ar, "portao_fecha": portao_fecha,
}
for _n, _c, _s, _q in (("exodus", 15, 17, 14000), ("savagebio", 33, 34, 14000), ("deathbird", 37, 39, 14000),
                       ("final", 43, 44, 60000)):
    for _d in (False, True):
        CASOS[f"{_n}_{'2p' if _d else '1p'}"] = (
            lambda md, c=_c, s=_s, q=_q, d=_d: ate_o_fim(md, c, s, d, q, morte=1101 if c == 43 else 601))
CASOS["exodus_morre"] = lambda md: ate_o_fim(md, 15, 17, False, morte_no_fim=True)
CASOS["savagebio_morre"] = lambda md: ate_o_fim(md, 33, 34, False, morte_no_fim=True)


def um(rom, caso, nucleo):
    md = (xm2.abrir_wide if nucleo == "w" else xm2.abrir)(rom)
    xm2.entrar(md)
    md.run(60)
    CASOS[caso](md)
    return 1 if FALHAS else 0


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if len(sys.argv) > 3:
        sys.exit(um(rom, sys.argv[2], sys.argv[3]))

    def roda(j):
        try:
            r = subprocess.run([sys.executable, __file__, rom, *j], capture_output=True, text=True, timeout=1500,
                               errors="replace")
            return j, r.returncode, r.stdout + r.stderr[-600:]
        except subprocess.TimeoutExpired:
            return j, 1, "FALHA tempo esgotado\n"
    ruins = 0
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as ex:
        for (caso, n), cod, texto in ex.map(roda, [(c, n) for c in CASOS for n in "nw"]):
            print(f"-- {caso} ({'Wide' if n == 'w' else 'normal'}): {'passou' if cod == 0 else 'FALHOU'}")
            if cod:
                ruins += 1
                print("\n".join("   " + ln for ln in texto.splitlines() if not ln.startswith("ok")))
    print(f"{'FALHOU' if ruins else 'passou'}: {ruins} caso(s) com falha")
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()
