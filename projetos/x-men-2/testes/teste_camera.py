"""Câmera nova 2 (v0.12): look-ahead x e y, mira, 2P, travas e o streamer do mapa. Tudo pela RAM, nos dois núcleos.

- vira: só de virar, parado, a vista se adianta LOOK_X (64; 80 no Wide) em ~0,5 s, dos dois lados; correndo
  fica nesse lugar; sem passo maior que CAM_VMAX.
- golpe: o lado não muda no meio de um ataque, mesmo com a direção oposta; quando acaba, vira.
- segura: parado segurando cima (0,5 s) ou baixo (1 s, v0.18): nada antes, depois LOOK_Y (para cima, até o pé na borda da
  tela); soltou, volta.
- mira_C: Cyclops, Gambit e Nightcrawler (chão): toque rápido não mexe; carregando com cima, baixo e diagonais
  a vista chega em ~0,25 s; soltou, volta (o Nightcrawler vai direto ao destino do teleporte).
- mira_ar_C: no ar a mira substitui a antecipação de queda.
- queda: sem mirar, a antecipação de queda continua (48).
- ataque_olhar, tiros_C, dois_ataque (v0.13): com a vista embaixo ou em cima, atacar não a mexe; entre um disparo
  e o próximo a mira fica enquanto a direção estiver presa; soltou, andou ou pulou, volta na hora.
- queda_media, queda_longa, queda_baixo, queda_mira, queda_roteiro, dois_queda (v0.13): a vista desce com a queda até o pé ficar em
  QUEDA_PE, o herói inteiro na tela, terreno certo, volta suave; com baixo preso emenda no olhar; a mira manda.
- agachado, dois_agachado (v0.18): golpe ou poder agachado zera a espera de 1 s; com a vista já embaixo não a tira;
  cima_ataque: para cima tudo como na $6CB2 (0,5 s, o golpe recomeça a conta).
- magneto_mira, voo, cai_baixo, dois_voo (v0.18): o Magneto mira com A ou B (no chão, baixo é o agachado); voando a vista
  vai para a direção vertical do voo e fica; caindo com baixo, qualquer X-Man, 80 px para baixo na hora; em 2P contam como mira.
- dois_x, dois_y, dois_mira: as combinações da spec, sempre com os dois na tela.
- trava: com a câmera travada (arena) a vista não se mexe com nada disso.
- troca: X-Man trocado, morto e devolvido, P2 que entra e sai: o look-ahead volta ao lugar.
- proprias: as fases com apply próprio (SiberiaB1, SavageA2) também têm a câmera nova.
- salto: salto de ~2700 px da câmera (o plano cabe em 64 x 32): o laço não para mais que PARADO_MAX quadros.
- lixo: rolagem longe do valor (o atalho da CloneA5 que parava o jogo ~2500 quadros): idem, e o terreno fica certo.
Rodar: python teste_camera.py [ROM]. Um caso: python teste_camera.py ROM CASO n|w. Sai 0 se passou.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P1, P2 = xm2.P1, xm2.P2
LX, LY = 0xFFFF10, 0xFFFF12
LOOK_Y, PE_MAX, PE_MIN, VMAX, PARADO_MAX = 80, 224, 64, 16, 12
CENA = 25                               # SavageC1: chão plano no começo
FALHAS = []
W = False


def conf(ok, msg):
    print(("ok    " if ok else "FALHA ") + msg)
    if not ok:
        FALHAS.append(msg)


s16 = xm2._s16


def cam(md):
    return s16(md.r16(xm2.CAM_X)), s16(md.r16(xm2.CAM_Y))


def tela(md, p=P1):
    (x, y), (cx, cy) = xm2.pos(md, p), cam(md)
    return x - cx, y - cy


def look(md):
    return s16(md.r16(LX)) >> 8, s16(md.r16(LY)) >> 8


def lado_px():
    return 80 if W else 64


def anda(md, n, *b, so_x=False):
    """Roda n quadros; devolve o maior passo da câmera e se os jogadores vivos ficaram na vista."""
    m, dentro = 0, True
    for _ in range(n):
        a = cam(md)
        md.run(1, *b)
        c = cam(md)
        m = max(m, abs(c[0] - a[0]), abs(c[1] - a[1]))
        for p in (P1, P2):
            if md.r16(p + 4) & 0xC000 == 0x8000 and md.r16(p + 0x68):
                x, y = tela(md, p)
                mg = 40 if W else 0
                ok = -mg <= x <= 320 + mg and (0 <= y <= 232 or so_x or md.r16(p + 4) & 0x1000)   # caindo, o y é do jogo
                if dentro and not ok:
                    print(f"      fora da vista: P{1 if p == P1 else 2} {x, y}, câmera {c}, P1 {tela(md)}, P2 {tela(md, P2)}, look {look(md)}")
                dentro &= ok
    return m, dentro


def fase(md, c, cena=CENA):
    xm2.com_xmen(md, c, cena)
    md.run(90)


def vida(md):
    for p in (P1, P2):
        if md.r16(p + 4) & 0xC000 == 0x8000:
            md.w16(p + 0x68, 0x700)
            md.w16(p + 0x6A, 0x100)


def virado(md, d):
    md.run(4, d)
    md.run(45)
    return tela(md)[0]


def vira(md):
    fase(md, xm2.WOLVERINE)
    vida(md)
    px = lado_px()
    for d, alvo in (("LEFT", 160 + px), ("RIGHT", 160 - px), ("LEFT", 160 + px)):
        x0 = tela(md)[0]
        md.run(4, d)
        m, _ = anda(md, 13)
        meio = tela(md)[0]
        m2, _ = anda(md, 25)
        conf(abs(tela(md)[0] - alvo) <= 2, f"parado, {d}: {x0} -> {tela(md)[0]} (alvo {alvo}), no meio {meio}")
        conf(min(x0, alvo) + 15 < meio < max(x0, alvo) - 15 or abs(x0 - alvo) < 4, f"  desliza (aos 15 quadros {meio})")
        conf(max(m, m2) <= VMAX, f"  maior passo {max(m, m2)}")
    md.run(45, "RIGHT")
    d = []
    for _ in range(40):
        vida(md)
        md.run(1, "RIGHT")
        d.append(tela(md)[0])
    conf(all(abs(v - (160 - px)) <= 8 for v in d), f"correndo fica à frente: herói em {min(d)}..{max(d)} (alvo {160 - px})")


def golpe(md):
    for c in (xm2.WOLVERINE, xm2.BEAST, 4):
        fase(md, c)
        vida(md)
        virado(md, "RIGHT")
        MV_ATQ = 0xFFFEC8
        md.run(2, "B")
        viu = trocou = 0
        for _ in range(11):                          # a direção oposta no meio do golpe
            md.run(1, "LEFT")
            if md.r8(MV_ATQ):
                viu += 1
                trocou += md.r8(0xFFFF26) != 0
        conf(viu > 4 and not trocou, f"X-Man {c}: golpe ({viu} quadros) segurando o outro lado: não vira ({trocou})")
        md.run(60, "LEFT")
        conf(look(md)[0] == -lado_px(), f"X-Man {c}: acabou o golpe, vira ({look(md)[0]})")


def segura(md):
    for c in range(7):                               # cada classe tem o seu agachar
        fase(md, c)
        md.run(100, "DOWN")
        a = look(md)[1]
        md.run(60)
        md.run(70, "UP")
        conf(a == LOOK_Y and look(md)[1] < -10, f"X-Man {c}: baixo {a}, cima {look(md)[1]}")
    fase(md, xm2.WOLVERINE)
    vida(md)
    for d, s in (("DOWN", 1), ("UP", -1)):
        y0 = tela(md)[1]
        alvo = y0 - LOOK_Y if s > 0 else min(y0 + LOOK_Y, PE_MAX)
        anda(md, 57 if d == "DOWN" else 27, d)
        cedo = tela(md)[1]
        m, _ = anda(md, 40, d)
        y = tela(md)[1]
        conf(cedo == y0, f"{d}: antes da espera nada ({y0} -> {cedo})")
        conf(abs(y - alvo) <= 1 and m <= VMAX, f"{d}: {y0} -> {y} (alvo {alvo}), maior passo {m}")
        ys = []
        for _ in range(70):
            md.run(1, d)
            ys.append(tela(md)[1])
        conf(max(ys) - min(ys) <= 1, f"{d}: segurando mais, fica ({min(ys)}..{max(ys)})")
        md.run(40)
        conf(tela(md)[1] == y0, f"{d}: soltou, volta ({tela(md)[1]})")
    md.run(20, "DOWN")
    md.run(3)
    md.run(20, "DOWN")
    conf(look(md)[1] == 0, "soltar no meio conta de novo")


def faixa_y(md, ciclo, vezes):
    """Repete o ciclo [(quadros, botões)]: câmera y mínima e máxima e quantas vezes A/B saiu do comando (atacou)."""
    ys, ataques, antes = [], 0, 0
    carga = md.r16(P1 + 0x9E)
    for _ in range(vezes):
        for q, b in ciclo:
            for _ in range(q):
                vida(md)
                md.run(1, *b)
                ys.append(cam(md)[1])
                est = md.r32(P1 + 0x5C) & 0xFFFFFF
                fora = est not in LIVRES
                nova = md.r16(P1 + 0x9E)
                ataques += (fora and not antes) or (nova < carga and fora)
                antes, carga = fora, nova
    return min(ys), max(ys), ataques


LIVRES = {0x1F383A, 0x1F39C4, 0x1F09D6, 0x1F0A48, 0x1F37F2, 0x1F364E, 0x1F35DC, 0x183E1A, 0x183BAE, 0x1B976C, 0x1B947C,
          0x1979A4, 0x19777E}


def ataque_olhar(md):
    """Com a vista já embaixo (ou em cima), soco, tiro e poder não a mexem; soltou a direção, volta."""
    for c in range(7):
        for d in ("DOWN", "UP"):
            for b in "BA":
                if b == "A" and c == xm2.NIGHTCRAWLER:
                    continue                         # teleporta: caso tiros_3
                fase(md, c)
                vida(md)
                if c == xm2.WOLVERINE and b == "A":
                    virado(md, "LEFT")               # a investida anda ~100 px: para a esquerda há chão
                y0 = cam(md)[1]
                md.run(105 if d == "DOWN" else 75, d)
                y = cam(md)[1]
                if c == xm2.WOLVERINE and b == "A":  # a câmera segue o herói no ar: confere só o olhar
                    ls = []
                    for _ in range(2):
                        for q, bt in ((3, ("A", d)), (45, (d,))):
                            for _ in range(q):
                                vida(md)
                                md.run(1, *bt)
                                ls.append(look(md)[1])
                    ok = min(ls) >= LOOK_Y - 8 if d == "DOWN" else max(ls) <= -24
                    conf(ok, f"X-Man {c} {d}: 2 investidas, olhar {min(ls)}..{max(ls)}")
                else:
                    a, z, n = faixa_y(md, [(3, (b, d)), (27, (d,))], 4)
                    conf(abs(y - y0) > 20 and z - a <= 2 and abs(a - y) <= 2 and n >= 2,
                         f"X-Man {c} {d}: 4x {b} ({n} ataques), câmera y {a}..{z} (era {y}, neutra {y0})")
                md.run(60)
                conf(look(md)[1] == 0, f"  soltou {d}: volta ({look(md)[1]})")
    fase(md, 1)                                      # e atirar não começa nada
    vida(md)
    y = cam(md)[1]
    a, z, n = faixa_y(md, [(3, ("B", "DOWN")), (12, ("DOWN",))], 4)
    conf(a == z == y and n >= 2, f"DOWN + soco com a vista no neutro: não começa ({a}..{z}, {n} ataques)")
    md.run(60)
    for solta in ("RIGHT", "C"):                     # andar e pular desfazem
        fase(md, 1)
        vida(md)
        md.run(105, "DOWN")
        faixa_y(md, [(3, ("B", "DOWN")), (27, ("DOWN",))], 1)
        md.run(6, solta)
        md.run(34, *((solta,) if solta != "C" else ()))
        conf(look(md)[1] < 60, f"depois do soco, {solta}: volta ({look(md)[1]})")


def primeiro(md, seq, limiar=1):
    """Roda [(quadros, botões)] e devolve o primeiro quadro com |olhar y| >= limiar (None se não houve)."""
    i = 0
    for q, b in seq:
        for _ in range(q):
            vida(md)
            md.run(1, *b)
            if abs(look(md)[1]) >= limiar:
                return i
            i += 1
    return None


def agachado(md):
    """v0.18: agachado a vista desce depois de 1 s; golpe e poder zeram a contagem; já embaixo, não a tiram;
    para cima continua 0,5 s e o golpe não zera."""
    for c in range(7):
        fase(md, c)
        vida(md)
        p = primeiro(md, [(100, ("DOWN",))])
        md.run(30, "DOWN")
        conf(p is not None and 57 <= p <= 62 and look(md)[1] == LOOK_Y, f"X-Man {c}: agachado desce aos {p} quadros ({look(md)[1]})")
        md.run(60)
        for b in "BA":
            if b == "A" and c == xm2.NIGHTCRAWLER:
                continue                             # teleporta
            fase(md, c)
            vida(md)
            if c == xm2.WOLVERINE and b == "A":
                virado(md, "LEFT")                   # a investida anda: para a esquerda há chão
            # a investida do Wolverine sai do chão: a antecipação do pulo mexe uns 4 px, isso é da v0.12
            p = primeiro(md, [(45, ("DOWN",)), (3, ("DOWN", b)), (200, ("DOWN",))], 20)
            conf(p is not None and p >= 108, f"X-Man {c}: agachado 45 quadros e {b}: desce só aos {p} (a contagem recomeça)")
            md.run(30, "DOWN")
            conf(look(md)[1] == LOOK_Y, f"  e desce inteira ({look(md)[1]})")
            md.run(60)


# medido na $6CB2 (v0.17 + buffer): cima 15 quadros, soco, cima de novo: quadro em que a vista começa a subir
CIMA_SOCO_6CB2 = {0: None, 1: 62, 2: 72, 3: 62, 4: 68, 5: 59, 6: 61}


def cima_ataque(md):
    """v0.18: para cima tudo como na $6CB2: o golpe recomeça a conta e socos seguidos com cima seguro não sobem a vista."""
    for c in range(7):
        fase(md, c)
        vida(md)
        p = primeiro(md, [(3, ("UP", "B")), (12, ("UP",))] * 6)
        conf(p is None, f"X-Man {c}: cima seguro com 6 socos seguidos: a vista não sobe ({p})")
        md.run(60)
        fase(md, c)
        vida(md)
        p = primeiro(md, [(15, ("UP",)), (3, ("UP", "B")), (60, ("UP",))])
        ref = CIMA_SOCO_6CB2[c]
        conf(p == ref or (p is not None and ref is not None and abs(p - ref) <= 2),
             f"X-Man {c}: cima 15 quadros, soco e cima: sobe aos {p} (na $6CB2, {ref})")
        md.run(60)


def trilha(md, n, *b):
    """n quadros com os botões: olhar y de cada quadro."""
    o = []
    for _ in range(n):
        vida(md)
        md.run(1, *b)
        o.append(look(md)[1])
    return o


def invencivel(md):
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)


def magneto_mira(md):
    """v0.18: o Magneto mira com A ou com B seguro (~0,1 s), como Cyclops e Gambit; toque não mira; no chão, baixo
    com A ou B é o agachado (1 s, golpe zera). Os outros não ganham mira com B."""
    for b in "AB":
        fase(md, xm2.MAGNETO)
        vida(md)
        o = trilha(md, 24, b, "UP")
        conf(o[3] == 0 and min(o[:14]) <= -24, f"Magneto {b}+cima no chão: mira ({o[::3]})")
        o = trilha(md, 12, b)
        conf(o[-1] == 0 and o[2] > -32, f"  soltou o direcional com {b} seguro: volta na hora ({o[::3]})")
        md.run(60)
        o = trilha(md, 3, b, "UP") + trilha(md, 25, "UP")
        conf(max(map(abs, o)) == 0, f"  toque de {b} com cima: não mira ({min(o)})")
        md.run(60)
        fase(md, xm2.MAGNETO)
        vida(md)
        o = trilha(md, 50, b, "DOWN")
        conf(max(o) == 0, f"Magneto {b}+baixo no chão: agachado, a mira não vale ({max(o)})")
        md.run(60)
    no_alto(md, xm2.MAGNETO, 35, 624, 1440)          # no ar, sem voar
    invencivel(md)
    o = trilha(md, 14, "B", "DOWN")
    conf(max(o) >= 20, f"Magneto B+baixo no ar: mira, até a cabeça no alto da vista ({o[::3]})")
    for c in (xm2.WOLVERINE, xm2.BEAST):
        fase(md, c)
        vida(md)
        o = trilha(md, 24, "B", "UP")
        conf(min(o) == 0, f"X-Man {c} B+cima: sem mira ({min(o)})")
        md.run(60)


def decolar(md, cena, x, y):
    no_alto(md, xm2.MAGNETO, cena, x, y)
    invencivel(md)
    md.run(2, "C")
    md.run(2)
    md.run(4, "C")


def voo(md):
    """v0.18: voando, a vista vai 80 px para a direção vertical do voo e fica lá soltando o direcional, até ele voar
    para outra; A ou B com direção manda enquanto ela está segura; soltou o C, queda; pousou, normal."""
    for cena, x, y in ((35, 624, 1440), (21, 3376, 2200)):
        decolar(md, cena, x, y)
        nome = xm2.FASES[cena]
        o = trilha(md, 30, "C", "DOWN")
        conf(o[-1] == LOOK_Y and max(o[:12]) >= 30, f"{nome}: voando para baixo, {o[::6]}")
        o = trilha(md, 40, "C")
        conf(min(o) == LOOK_Y, f"  soltou o direcional: fica ({min(o)}..{max(o)})")
        o = trilha(md, 40, "C", "UP")
        o2 = trilha(md, 40, "C")
        conf(o[-1] == -LOOK_Y and max(o2) == -LOOK_Y, f"  para cima e soltou: {o[::6]}, depois {max(o2)}")
        o = trilha(md, 36, "C", "A", "DOWN")
        conf(o[-1] > 40, f"  A+baixo voando: a mira manda ({o[::6]})")
        o = trilha(md, 40, "C", "A")
        no_limite = tela(md)[1] >= PE_MAX - 2              # com A+baixo ele seguiu voando para baixo: o pé chegou ao limite
        conf((o[-1] <= -40 or (no_limite and o[-1] < 0)) and abs(o[-1] - o[-8]) <= 2,
             f"  soltou o direcional com A: volta ao voo guardado ({o[::6]}, pé {tela(md)[1]})")
        md.run(30, "C")
        o = trilha(md, 24, "C", "RIGHT")
        conf(o[-1] == 0, f"  voando para o lado: neutra ({o[::6]})")
        trilha(md, 24, "C", "UP")
        o = trilha(md, 20)
        conf(max(o) > -LOOK_Y + 20, f"  soltou o C: o voo guardado acaba, vale a queda ({o[::5]})")
    decolar(md, 35, 624, 1440)
    trilha(md, 20, "C", "DOWN")
    for _ in range(200):
        vida(md)
        md.run(1, "DOWN")
        if not md.r16(P1 + 4) & 0x1000:
            break
    md.run(90)
    conf(look(md)[1] == 0, f"  pousou e soltou: volta ao normal ({look(md)[1]})")


def cai_baixo(md):
    """v0.18: qualquer X-Man caindo com baixo seguro leva a vista 80 px para baixo na hora; soltou, a antecipação de
    queda; pousou com baixo seguro, fica embaixo (já desceu)."""
    for c in range(7):
        fase(md, c)
        vida(md)
        md.run(30)
        trilha(md, 14, "C")
        o, pes, noar = [], [], []
        for _ in range(70):
            vida(md)
            md.run(1, "DOWN")
            o.append(look(md)[1])
            if md.r16(P1 + 4) & 0x1000:
                pes.append(tela(md)[1])
                noar.append(o[-1])
        # na hora, até onde a cabeça cabe (o pé não sobe da linha QUEDA_PE); pousou, fica embaixo
        conf(max(noar) >= 50 and o[-1] == LOOK_Y and min(pes) >= ALTURA,
             f"X-Man {c}: caindo com baixo, no ar até {max(noar)}, depois {o[-1]}; pé no ar >= {min(pes)}")
        o = trilha(md, 40)
        conf(o[-1] == 0, f"  soltou: volta ({o[::8]})")
    fase(md, xm2.WOLVERINE)                         # soltou no meio da queda: volta à antecipação
    vida(md)
    md.run(30)
    trilha(md, 14, "C")
    o = trilha(md, 30, "DOWN")
    o2 = trilha(md, 12)
    conf(o[-1] >= 40 and max(o2[8:]) <= 48, f"Wolverine: soltou o baixo no ar, volta à antecipação ({o[-1]} -> {o2[::3]})")
    no_alto(md, xm2.WOLVERINE, 35, 624, 1440)          # queda longa com baixo: a da queda longa, que mostra mais
    r, _ = cai(md, "DOWN")
    pe = min(v[1] for v in r if v[0])
    conf(pe <= QUEDA_PE + 8 and min(v[1] for v in r) >= ALTURA and max(abs(v[3]) for v in r) <= QUEDA_VMAX, f"  queda longa com baixo: pé chega a {pe} (sem baixo, {QUEDA_PE})")


def dois_voo(md):
    """v0.18, 2P: voo e queda com baixo contam como mira: anda até o limite em que o outro aparece."""
    dois_fase(md, xm2.MAGNETO)
    invencivel(md)
    md.run(60)
    md.run(2, "C")
    md.run(2)
    md.run(14, "C")
    o = trilha(md, 20, "C", "UP")
    o2 = trilha(md, 40, "C")
    conf(max(o2) < -8 and max(o2) - min(o2) <= 2, f"2P: P1 voou para cima e soltou: fica ({o[::5]}, {min(o2)}..{max(o2)})")
    trilha(md, 60)
    md.run(60)
    trilha(md, 14, "2:C")
    o = trilha(md, 30, "2:DOWN")
    conf(max(o) > 10, f"2P: P2 caindo com baixo: a vista desce ({o[::5]})")
    md.run(90)


def dois_agachado(md):
    dois_fase(md, 1)
    vida(md)
    md.run(60)
    p = primeiro(md, [(100, ("DOWN", "2:DOWN"))])
    conf(p is not None and 57 <= p <= 62, f"2P: os dois agachados, desce aos {p}")
    md.run(60)
    p = primeiro(md, [(45, ("2:DOWN",)), (3, ("2:DOWN", "2:B")), (200, ("2:DOWN",))])
    conf(p is not None and p >= 105, f"2P: só o P2 agachado, soca aos 45: desce aos {p}")
    md.run(60)
    p = primeiro(md, [(45, ("2:DOWN",)), (3, ("2:DOWN", "B")), (200, ("2:DOWN",))])
    conf(p is not None and 57 <= p <= 62, f"2P: P2 agachado, o P1 soca: não zera a do P2 ({p})")
    md.run(60)


def tiros(md, c):
    """Vários disparos mirando: a câmera y não oscila entre eles, com a direção presa ou solta por instantes."""
    if c == xm2.NIGHTCRAWLER:                        # teleporta: o olhar não volta ao neutro entre um e outro
        for d, s in (("UP", -1), ("DOWN", 1)):
            fase(md, c)
            vida(md)
            md.run(14, "A")
            md.run(22, "A", d)
            ls = []
            for _ in range(2):
                for q, b in ((1, (d,)), (70, (d,)), (22, ("A", d))):
                    for _ in range(q):
                        vida(md)
                        md.run(1, *b)
                        ls.append(look(md)[1] * s)
            conf(min(ls) >= 24, f"2 teleportes com {d} preso: olhar sempre para o lado da mira ({min(ls)}..{max(ls)})")
            md.run(1, d)
            md.run(150)
            conf(abs(look(md)[1]) <= 48 and md.r8(0xFFFF28) == 0, f"  soltou, volta ({look(md)[1]})")
        return
    for dirs in (("UP", "RIGHT"), ("DOWN", "RIGHT"), ("UP",), ("DOWN",)):
        nome = "+".join(dirs)
        for vao in (1, 6, 14):                       # quadros entre soltar A e apertar de novo, a direção sempre presa
            fase(md, c)
            vida(md)
            y0 = cam(md)[1]
            md.run(14, "A")
            md.run(26, "A", *dirs)
            y = cam(md)[1]
            x0 = xm2.pos(md)[0]
            a, z, n = faixa_y(md, [(vao, dirs), (24, ("A",) + dirs)], 5)
            conf(abs(y - y0) > 20 and z - a <= 2 and abs(a - y) <= 2 and n >= 4,
                 f"X-Man {c} {nome}, {n} tiros, {vao} quadros entre eles: câmera y {a}..{z} (era {y}, neutra {y0})"
                 f"{' andou' if xm2.pos(md)[0] != x0 else ''}")
        md.run(3, *dirs)
        l0 = look(md)[1]
        md.run(3)
        l1 = look(md)[1]
        md.run(20)
        conf(abs(l0) > 20 and abs(l1) < abs(l0) and look(md)[1] == 0,
             f"  soltou a direção: {l0} -> {l1} em 3 quadros, depois {look(md)[1]}")
    fase(md, c)                                      # mudar a mira responde na hora
    vida(md)
    md.run(14, "A")
    md.run(20, "A", "UP")
    md.run(20, "A", "DOWN")
    conf(look(md)[1] >= LOOK_Y - 8, f"mira de cima para baixo: {look(md)[1]} em 20 quadros")
    md.run(14, "A", "RIGHT")
    conf(look(md)[1] == 0, f"mira reta: volta na hora ({look(md)[1]})")


def dois_ataque(md):
    dois_fase(md, 1)
    if md.r8(xm2.P2_CHAR) == xm2.NIGHTCRAWLER:
        md.run(200)
        xm2.escolher(md, 2, p2=True)
        md.run(120)
    vida(md)
    md.run(60)
    y0 = cam(md)[1]
    for _ in range(105):
        vida(md)
        md.run(1, "DOWN")
    y = cam(md)[1]
    a, z, n = faixa_y(md, [(3, ("B", "DOWN")), (27, ("DOWN",))], 4)
    conf(y - y0 > 10 and z - a <= 2 and n >= 2, f"2P: P1 agachado, {n} socos: câmera y {a}..{z} (neutra {y0})")
    a, z, _ = faixa_y(md, [(3, ("DOWN", "2:B")), (27, ("DOWN",))], 4)
    conf(z - a <= 2, f"2P: P1 agachado, P2 ataca parado: {a}..{z}")
    md.run(60)
    conf(look(md)[1] == 0, f"2P: soltou, volta ({look(md)[1]})")
    md.run(14, "A")
    md.run(26, "A", "UP", "RIGHT")
    y = cam(md)[1]
    a, z, n = faixa_y(md, [(1, ("UP", "RIGHT")), (5, ("UP", "RIGHT")), (24, ("A", "UP", "RIGHT"))], 4)
    conf(y0 - y > 10 and z - a <= 2 and n >= 3, f"2P: P1 mira na diagonal, {n} tiros: câmera y {a}..{z} (neutra {y0})")


def mira(md, c):
    fase(md, c)
    vida(md)
    y0 = tela(md)[1]
    for d in ("UP", "DOWN"):                         # toque rápido
        l = 0
        md.run(4, "A", d)
        for _ in range(20):
            md.run(1)
            l = max(l, abs(look(md)[1]))
        conf(l == 0, f"toque rápido com {d}: nada ({l})")
        md.run(100)
    for dirs in (("DOWN",), ("DOWN", "RIGHT"), ("UP",), ("UP", "LEFT")):
        fase(md, c)
        vida(md)
        s = 1 if "DOWN" in dirs else -1
        y0 = tela(md)[1]
        alvo = y0 - LOOK_Y if s > 0 else min(y0 + LOOK_Y, PE_MAX)
        md.run(10, "A")
        x0 = xm2.pos(md)
        n = 0
        while md.r16(P1 + 0x9E) and n < 40 and abs((xm2.pos(md)[1] - cam(md)[1]) - alvo) > 8:
            vida(md)
            md.run(1, "A", *dirs)
            n += 1
        andou = xm2.pos(md) != x0
        conf(n <= 18, f"mira {'+'.join(dirs)}: chega ({tela(md)[1]}, alvo {alvo}) em {n} quadros{' (andando)' if andou else ''}")
        md.run(15, "A", *dirs)
        alvo_y = cam(md)[1]
        if c != xm2.NIGHTCRAWLER:
            md.run(1)
            md.run(22)
            conf(look(md)[1] == 0, f"  soltou, volta ({look(md)[1]})")
            continue
        md.run(1, *dirs)
        contra, ant, l0 = 0, cam(md)[1], look(md)[1]
        for _ in range(90):
            md.run(1)
            if not md.r8(P1 + 0x93) & 0x40:
                break
            contra = max(contra, (ant - cam(md)[1]) * s)
            ant = cam(md)[1]
        y = tela(md)[1]
        conf(contra <= 1 and 0 <= y <= 232, f"  teleporte {'+'.join(dirs)}: vai direto, sem voltar (recuo {contra}), herói em y {y}")
        md.run(60)
        conf(look(md)[1] in (0, 48, -24) or abs(look(md)[1]) < 48, f"  depois volta ao normal ({look(md)[1]})")


def mira_ar(md, c):
    for d, s in (("UP", -1), ("DOWN", 1)):
        fase(md, c)
        vida(md)
        md.run(12, "C")
        md.run(8, "C", "A")
        viu, r = [], 0
        for _ in range(22):
            md.run(1, "A", d)
            if md.r16(P1 + 4) & 0x1000 and md.r8(0xFFFF28) in (1, 255):
                viu.append(look(md)[1])
                y, l = tela(md)[1], look(md)[1]
        if s < 0:
            conf(len(viu) > 6 and min(viu) < -24 or (viu and y >= PE_MAX - 6), f"no ar, mira {d}: {viu[:3]}..{viu[-1:]} pé em {y}")
        else:
            conf(len(viu) > 6 and (max(viu) > 48 or y <= PE_MIN + 8), f"no ar, mira {d}: {viu[:3]}..{viu[-1:]} pé em {y}")
        conf(all(v * s >= 0 for v in viu[4:]), f"  só para o lado da mira ({min(viu, default=0)}..{max(viu, default=0)})")


def queda(md):
    fase(md, xm2.WOLVERINE)
    vida(md)
    md.run(20, "C")
    m = 0
    for _ in range(60):
        md.run(1)
        m = max(m, look(md)[1])
    conf(5 < m <= 48, f"queda sem mirar: antecipa {m} (até 48)")


QUEDA_PE, QUEDA_VMAX, ALTURA = 96, 24, 88
POCOS = ((29, 176, 40), (21, 3376, 1820), (4, 3700, 40), (39, 1904, 90), (35, 624, 1440))


def no_alto(md, c, cena, x, y):
    """O X-Man c parado no ar em (x, y), com a câmera já no lugar."""
    fase(md, c, cena)
    vida(md)
    xm2.teleporte(md, x, y, quadros=20)
    for _ in range(25):
        por(md, P1, x, y)
        md.w16(P1 + 0x18, 0)
        md.run(1)


def cai(md, *b, extra=110):
    """Até o pouso e mais 'extra' quadros: [(no ar, pé na tela, look y, passo da câmera, y da câmera, células de terreno erradas)]."""
    r, fim = [], None
    for i in range(400):
        vida(md)
        a = cam(md)[1]
        md.run(1, *b)
        ar = bool(md.r16(P1 + 4) & 0x1000)
        e = xm2.terreno(md)
        erro = sum(e[:3]) if W else e[1]
        r.append((ar, tela(md)[1], look(md)[1], cam(md)[1] - a, cam(md)[1], erro))
        if fim is None and not ar and i > 5:
            fim = i
        if fim is not None and i > fim + extra:
            break
    return r, fim


def queda_media(md):
    no_alto(md, 1, 25, 720, 40)
    r, fim = cai(md)
    m = max(v[2] for v in r)
    conf(fim and 30 <= m <= 80, f"queda de 264 px: antecipa {m}")
    conf(all(v[1] >= ALTURA for v in r[fim - 8:]) and max(abs(v[3]) for v in r) <= QUEDA_VMAX, "  herói inteiro, sem tranco")
    conf(r[-1][2] == 0, f"  volta ao neutro ({r[-1][2]})")


def queda_longa(md):
    for k, (cena, x, y) in enumerate(POCOS):
        no_alto(md, (1, 5, 3, 4, 0)[k], cena, x, y)
        y0 = xm2.pos(md)[1]
        r, fim = cai(md)
        if not fim:
            conf(False, f"{xm2.FASES[cena]}: não pousou")
            continue
        ar = [v for v in r[:fim]]
        firme = [v[1] for v in ar[62:fim - 12]]      # o fim do mapa para a câmera antes do pouso
        conf(all(QUEDA_PE - 4 <= v <= QUEDA_PE + 14 for v in firme[4:]) if len(firme) > 5 else min(v[1] for v in ar[30:]) < 115,
             f"{xm2.FASES[cena]}: queda de {xm2.pos(md)[1] - y0} px, pé chega a {min(v[1] for v in ar[30:])} (alvo {QUEDA_PE})")
        conf(min(v[1] for v in r[35:]) >= ALTURA, f"  cabeça na tela: pé no mínimo em {min(v[1] for v in r[35:])}")
        conf(max(abs(v[3]) for v in r) <= QUEDA_VMAX, f"  maior passo da câmera {max(abs(v[3]) for v in r)}")
        ruins = sum(bool(v[5]) for v in r)           # a 100% o laço atrasa 1 quadro (o original também, na CloneA1)
        conf(ruins <= (0 if os.environ.get("MD_OC") else 2), f"  terreno errado em {ruins} quadros")
        pos = [v[2] for v in r[fim + 1:]]
        conf(pos[-1] == 0 and all(b <= a for a, b in zip(pos, pos[1:])) and max(abs(v[3]) for v in r[fim + 12:]) <= 5,
             f"  pousou: volta sem sobe e desce ({pos[0]} -> {pos[-1]}), passo até {max(abs(v[3]) for v in r[fim + 12:])}")


def queda_baixo(md):
    for c, poco in ((1, (39, 1904, 90)), (xm2.WOLVERINE, (29, 400, 40)), (xm2.BEAST, (29, 176, 40))):
        no_alto(md, c, *poco)
        r, fim = cai(md, "DOWN", extra=90)
        ls = [v[4] for v in r[fim + 8:]]             # a câmera alcança o pouso em ~8 quadros
        sobe = all(b >= a for a, b in zip(ls, ls[1:]))
        desce = all(b <= a for a, b in zip(ls, ls[1:]))
        conf((sobe or desce) and r[-1][2] > 20, f"X-Man {c} pousa com baixo preso: câmera y {ls[0]} -> {ls[-1]}, "
             f"num sentido só (olhar {r[-1][2]})")


def queda_mira(md):
    no_alto(md, 1, 29, 176, 40)
    md.run(50)
    md.run(14, "A")
    md.run(16, "A", "UP")
    conf(look(md)[1] < 0 and md.r16(0xFFFF3C) == 0, f"mirando para cima na queda longa: manda a mira ({look(md)[1]})")


def queda_roteiro(md):
    """A queda lenta da CloneA2 e da AvalonA2 e a descida do voo do Magneto ficam como eram."""
    for cena in (41, 13):
        xm2.com_xmen(md, xm2.WOLVERINE, cena)
        lenta = longa = 0
        for _ in range(420):
            vida(md)
            md.run(1)
            lenta += md.r32(P1 + 0x5C) & 0xFFFFFF == 0x1F2572
            longa += md.r16(0xFFFF3C) != 0
        conf(lenta > 60 and not longa, f"{xm2.FASES[cena]}: {lenta} quadros de queda lenta, {longa} com a vista da queda longa")
    no_alto(md, 6, 29, 176, 40)
    md.run(2)
    md.run(10, "C")
    longa = voo = 0
    for _ in range(200):
        vida(md)
        md.run(1, "C", "DOWN")
        voo += bool(md.r16(P1 + 4) & 0x1000) and s16(md.r16(P1 + 0x18)) == 0x280
        longa += md.r16(0xFFFF3C) != 0
    conf(voo > 60 and not longa, f"Magneto descendo em voo ({voo} quadros): {longa} com a vista da queda longa")


def dois_queda(md):
    dois_fase(md, xm2.WOLVERINE)
    xm2.com_xmen(md, xm2.WOLVERINE, 29)
    md.run(90)
    vida(md)
    for _ in range(45):
        for p, x in ((P1, 170), (P2, 200)):
            por(md, p, x, 60)
            md.w16(p + 0x18, 0)
            md.w16(p + 0x16, 0)
            md.w16(p + 4, md.r16(p + 4) | 0x1000)
        md.run(1, "C", "2:C")
    m, dentro, pes = 0, True, []
    for i in range(130):
        vida(md)
        a = cam(md)[1]
        md.run(1)
        t = [tela(md, p)[1] for p in (P1, P2)]
        if all(md.r16(p + 4) & 0x1000 for p in (P1, P2)) and md.r8(xm2.VIVOS) == 2:
            m = max(m, cam(md)[1] - a)
            if i > 40:
                dentro &= all(80 <= v <= 224 for v in t)
                pes.append(min(t))
    conf(len(pes) > 20 and dentro, f"2P caindo juntos: os dois na tela, o mais alto com o pé em {pes[:1]}..{pes[-1:]}")
    conf(len(pes) > 20 and pes[-1] <= QUEDA_PE + 14, f"  a vista mostra o que vem embaixo, maior passo {m}")


def por(md, p, x, y):
    md.write(p + 8, (x << 8).to_bytes(4, "big"))
    md.write(p + 12, (y << 8).to_bytes(4, "big"))


def dois_fase(md, c, c2=None):
    fase(md, c)
    vida(md)
    x, y = xm2.pos(md)
    x2 = xm2.pos(md, P2)[0]
    conf(md.r8(xm2.VIVOS) == 2, f"2P em campo: P1 x {x}, P2 x {x2}")


def dois_x(md):
    dois_fase(md, xm2.WOLVERINE)
    px = lado_px()
    md.run(4, "RIGHT", "2:RIGHT")
    anda(md, 60)
    meio = lambda: (xm2.pos(md)[0] + xm2.pos(md, P2)[0]) // 2 - cam(md)[0]
    conf(abs(meio() - (160 - px)) <= 3, f"os dois para a direita: meio em {meio()} (alvo {160 - px})")
    md.run(6, "LEFT", "2:RIGHT")
    anda(md, 60)
    conf(abs(meio() - 160) <= 3, f"um para cada lado: meio em {meio()}")
    md.run(6, "LEFT", "2:LEFT")
    _, d = anda(md, 60)
    conf(abs(meio() - (160 + px)) <= 3 and d, f"os dois para a esquerda: meio em {meio()}")
    dentro = True                                    # longe um do outro: adianta menos, ninguém sai
    for i in range(14):
        vida(md)
        _, d = anda(md, 10, "RIGHT" if i % 5 else "LEFT", "2:LEFT", so_x=True)
        dentro &= d
    sep = abs(xm2.pos(md)[0] - xm2.pos(md, P2)[0])
    conf(dentro and sep > 180, f"afastando-se até {sep} px: os dois na vista em x (o y com um bem abaixo do outro é o do jogo)")
    for b in (("RIGHT", "2:RIGHT"), ("LEFT", "2:LEFT"), ("LEFT", "2:RIGHT")):
        vida(md)
        md.run(6, *b)
        _, d = anda(md, 60)
        conf(d, f"  longe, {b}: na vista, P1 {tela(md)[0]} P2 {tela(md, P2)[0]}, look {look(md)[0]}")


def dois_y(md):
    dois_fase(md, xm2.WOLVERINE)
    md.run(60)
    anda(md, 60, "DOWN", "2:LEFT")
    conf(look(md)[1] <= 1, f"P2 andando: segurar baixo não mexe ({look(md)[1]})")
    anda(md, 30)
    vida(md)
    _, d = anda(md, 100, "DOWN")         # baixo: 1 s de espera (v0.18)
    l = look(md)[1]
    alvo = min(LOOK_Y, min(xm2.pos(md)[1], xm2.pos(md, P2)[1]) - (cam(md)[1] - l) - PE_MIN)
    conf(abs(l - alvo) <= 2 and l > 10 and d, f"os dois parados, um segura baixo: {l} (alvo {alvo}), na vista")
    anda(md, 70, "DOWN", "2:UP")
    conf(abs(look(md)[1]) <= 1, f"um cima e um baixo: {look(md)[1]}")


def dois_mira(md):
    dois_fase(md, 1)
    if md.r8(xm2.P2_CHAR) not in (2, 3):
        md.run(200)
        xm2.escolher(md, 2, p2=True)
        md.run(120)
    vida(md)
    c2 = md.r8(xm2.P2_CHAR)
    md.run(12, "A")
    _, d = anda(md, 24, "A", "DOWN")
    l = look(md)[1]
    conf(l > 30 and d, f"P1 mira para baixo: {l}, os dois na vista (P1 {tela(md)}, P2 {tela(md, P2)})")
    anda(md, 30)
    _, d = anda(md, 14, "A")
    _, d = anda(md, 24, "A", "UP")
    conf(look(md)[1] < -10 and d, f"P1 mira para cima: {look(md)[1]}, os dois na vista (P1 {tela(md)}, P2 {tela(md, P2)})")
    if c2 in (1, 2, 3):
        anda(md, 40)
        vida(md)
        md.run(14, "A", "2:A")
        _, d = anda(md, 24, "A", "UP", "2:A", "2:DOWN")
        conf(abs(look(md)[1]) <= 1 and d, f"P1 cima e P2 ({c2}) baixo: {look(md)[1]}")
    else:
        conf(False, f"P2 é o X-Man {c2}: a combinação não foi testada")


def trava(md):
    fase(md, 1)
    vida(md)
    cam_o = md.r32(0xFFCC4A) & 0xFFFFFF
    a = cam(md)
    md.w16(cam_o + 0x30, a[0])
    md.w16(cam_o + 0x2C, 0)
    md.w16(cam_o + 0x4A, md.r16(cam_o + 0x4A) | 3)
    md.run(60)
    a, m = cam(md), 0
    for b in (("LEFT",), (), ("RIGHT",), (), ("DOWN",), ("UP",), ("A",), ("A", "DOWN"), ("A", "UP"), ()):
        for _ in range(45):
            md.run(1, *b)
            c = cam(md)
            m = max(m, abs(c[0] - a[0]), abs(c[1] - a[1]))
    conf(m == 0, f"câmera travada: andou {m} px")


def troca(md):
    import teste_progresso as tp
    fase(md, 1)
    vida(md)
    virado(md, "LEFT")
    md.run(12, "A")
    md.run(20, "A", "DOWN")
    conf(look(md)[1] > 60, f"mirando para baixo: {look(md)[1]}")
    conf(tp.mata(md), "morreu mirando")
    for _ in range(3):
        tp.volta(md)
        if not md.r8(tp.XP_ABERTA):
            break
    md.run(150)
    conf(tp.em_campo(md) and look(md)[1] == 0 and abs(abs(look(md)[0]) - lado_px()) <= 1,
         f"outro X-Man em campo: look {look(md)}, herói em {tela(md)}")
    esp = 160 + (lado_px() if md.r8(P1 + 0x2E) & 0x10 else -lado_px())
    conf(abs(tela(md)[0] - esp) <= 2 or cam(md)[0] <= 40, f"  enquadrado para onde ele olha: {tela(md)[0]} (alvo {esp})")
    md.run(3, "2:START")                             # P2 entra
    for _ in range(40):
        md.run(10)
        if md.r8(xm2.VIVOS) == 2:
            break
        md.run(2, "2:B")
    if md.r8(xm2.VIVOS) == 2:
        md.run(120)
        _, d = anda(md, 30)
        conf(d, f"P2 entrou: os dois na vista, look {look(md)}")
        import robo  # noqa: F401
        md.w16(P2 + 0x68, 0)
        md.w16(P2 + 4, md.r16(P2 + 4) & ~0xC000)
        md.run(120)
        conf(look(md)[1] == 0 and -40 <= tela(md)[0] <= 360, f"P2 saiu: look {look(md)}, herói em {tela(md)}")
    else:
        conf(False, "P2 não entrou")


def proprias(md):
    for cena in (0, 29):
        fase(md, xm2.WOLVERINE, cena)
        vida(md)
        md.run(80, "RIGHT")
        vida(md)
        md.run(40)
        mn = s16(md.r16(0xFFC770)) + (40 if W else 0)
        mx = s16(md.r16(0xFFC772)) - (40 if W else 0)
        for d in ("LEFT", "RIGHT"):
            vida(md)
            md.run(4, d)
            md.run(50)
            px = lado_px() * (1 if d == "LEFT" else -1)
            x = xm2.pos(md)[0]
            alvo = min(max(x - 160 - px, mn), mx)
            conf(abs(cam(md)[0] - alvo) <= 2, f"{xm2.FASES[cena]}, {d}: câmera em {cam(md)[0]} (alvo {alvo})")


def parado_max(md, n, *b):
    q, k, m = md.r16(xm2.QUADRO_FASE), 0, 0
    for _ in range(n):
        vida(md)
        md.run(1, *b)
        nq = md.r16(xm2.QUADRO_FASE)
        k = k + 1 if nq == q else 0
        m, q = max(m, k), nq
    return m


def salto(md):
    fase(md, xm2.WOLVERINE, 39)
    cam_o = md.r32(0xFFCC4A) & 0xFFFFFF
    for x, y in ((3000, 300), (200, 688)):
        por(md, P1, x, y)
        md.w16(cam_o + 0x30, x - 160)
        md.w16(cam_o + 0x32, max(0, y - 190))
        p = parado_max(md, 60)
        e = xm2.terreno(md)
        conf(p <= PARADO_MAX, f"salto para x {x}: o laço para no máximo {p} quadros")
        conf(not e[1], f"  terreno certo no plano ({e[1]} de {e[0]} células erradas)")


def lixo(md):
    """O que o atalho do clone de Magneto fazia: rolagem e coluna desenhada a ~15000 px da câmera."""
    fase(md, xm2.BEAST)
    for d in (15360, -20000, 30000):
        for a in (0xFFC73E, 0xFFC736):
            md.w16(a, (md.r16(a) + d) & 0xFFFF)
        md.w16(0xFFC72E, (md.r16(0xFFC72E) - d) & 0xFFFF)
        p = parado_max(md, 30, "LEFT")
        p = max(p, parado_max(md, 30, "RIGHT"))
        conf(p <= PARADO_MAX, f"rolagem {d:+d}: o laço para no máximo {p} quadros")


CASOS = {"vira": (vira, 0), "golpe": (golpe, 0), "segura": (segura, 0), "queda": (queda, 0), "trava": (trava, 0),
         "mira_1": (lambda md: mira(md, 1), 0), "mira_2": (lambda md: mira(md, 2), 0), "mira_3": (lambda md: mira(md, 3), 0),
         "mira_ar_1": (lambda md: mira_ar(md, 1), 0), "mira_ar_2": (lambda md: mira_ar(md, 2), 0),
         "mira_ar_3": (lambda md: mira_ar(md, 3), 0),
         "ataque_olhar": (ataque_olhar, 0), "tiros_1": (lambda md: tiros(md, 1), 0), "tiros_2": (lambda md: tiros(md, 2), 0),
         "tiros_3": (lambda md: tiros(md, 3), 0), "dois_ataque": (dois_ataque, 1), "agachado": (agachado, 0), "cima_ataque": (cima_ataque, 0), "dois_agachado": (dois_agachado, 1), "magneto_mira": (magneto_mira, 0), "voo": (voo, 0),
         "cai_baixo": (cai_baixo, 0), "dois_voo": (dois_voo, 1),
         "queda_media": (queda_media, 0), "queda_longa": (queda_longa, 0), "queda_baixo": (queda_baixo, 0),
         "queda_mira": (queda_mira, 0), "dois_queda": (dois_queda, 1), "queda_roteiro": (queda_roteiro, 0),
         "dois_x": (dois_x, 1), "dois_y": (dois_y, 1), "dois_mira": (dois_mira, 1),
         "troca": (troca, 0), "proprias": (proprias, 0), "salto": (salto, 0), "lixo": (lixo, 0)}


def um(rom, caso, nucleo):
    global W
    W = nucleo == "w"
    md = (xm2.abrir_wide if W else xm2.abrir)(rom)
    f, dois = CASOS[caso]
    xm2.entrar(md, bool(dois))
    f(md)
    return 1 if FALHAS else 0


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if len(sys.argv) > 3:
        sys.exit(um(rom, sys.argv[2], sys.argv[3]))

    def roda(j):
        r = subprocess.run([sys.executable, __file__, rom, *j], capture_output=True, text=True, errors="replace")
        return j, r.returncode, r.stdout + r.stderr[-600:]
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
