"""Passo 7: movimento estilo Dead Cells (patch/movimento.asm). Um caso por mecânica, medido por RAM.

- aceleração: andar chega à velocidade máxima em poucos quadros e vira na hora (original: 80 por quadro, 12+);
- coyote: andando para fora da beirada, C nos primeiros quadros no ar ainda pula (original: cai); depois da
  janela não pula;
- buffer: C apertado pouco antes de pousar vira pulo ao pousar (original: nada); cedo demais não;
- corte: toque curto de C pula bem menos que no original (Beast e Magneto); segurado, igual;
- dash: toque duplo (3 botões) anda ~72 px em 12 quadros para a frente; Y (6 botões) é esquiva para trás
  (~66 px, continua olhando para a frente, quadro fixo de fim de pulo, para no fim); invencível (+$6A do jogo),
  no ar reto; recarga; um toque só ou toque duplo no 6 botões não dá dash; o P2 também;
- cancelar ataque: B e logo C pula; B e direção segura anda (original: espera o golpe acabar);
- pulo duplo (Nightcrawler, Psylocke, Wolverine) no começo, no topo e perto do chão, caindo da beirada e depois
  do dash no ar; um só por pulo (original: só numa janela de vy);
- regressões da v0.5: aperto normal de C (8-16 quadros) pula como a v0.4; Wolverine escalando não é tirado da
  escalada, e um estado livre com o bit de escalada (+6 $2000) pousa.
O modo "orig" roda os mesmos casos na ROM original e confere que ela NÃO faz nada disso (o teste mede algo).
Rodar: python teste_movimento.py [ROM]. Sem modo, roda 6 botões, 3 botões, Wide 6, Wide 3 e a original,
cada um num processo (um MD por processo). Sai 0 se passou, 1 se falhou.
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P1, P2 = xm2.P1, xm2.P2
MV = 0xFFFEC0                    # bloco do P1 ($10 bytes; P2 em +$10), ver movimento.asm
MV_DASH, MV_REC, MV_CANC, MV_NCOY, MV_NDASH = 3, 4, 0xC, 0xD, 0xE
MV_NBUF = 0xFFFEE2
DASH_QUADROS, DASH_INVUL, DASH_RECARGA = 12, 14, 30   # movimento.asm
SAVAGE = 25                      # SavageC1: começo plano, céu aberto, beirada à direita (sai do chão em x ~479)
FALHAS = []
ORIG = False


def conf(ok, msg):
    if ORIG:                     # na original cada mecânica tem de NÃO acontecer
        ok = not ok
        msg = "original sem: " + msg
    print(("ok    " if ok else "FALHA ") + msg)
    if not ok:
        FALHAS.append(msg)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def no_ar(md, p=P1):
    return bool(md.r16(p + 4) & 0x1000)


def vx(md, p=P1):
    return s16(md.r16(p + 0x16))


def mv(md, off, p=0):
    return md.r8(MV + 16 * p + off)


def ndash(md, p=0):
    return md.r16(MV + 16 * p + MV_NDASH)


def preparar(md, c, cena=SAVAGE):
    """X-Men `c` parado no começo de `cena`, invencível pela trapaça do jogo (inimigos não atrapalham a
    medida; o dash é medido pelo +$6A). Devolve o estado salvo."""
    xm2.com_xmen(md, c, cena)
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)
    md.run(90)
    return md.save_state()


def caso_acel(md, s):
    md.load_state(s)
    vmax = 900                                   # Beast, registro +$1C
    n = next((i for i in range(1, 30) if md.run(1, "RIGHT") and vx(md) >= vmax), 99)
    conf(n <= 6, f"aceleração: Beast a {vmax} em {n} quadros (original 13)")
    md.load_state(s)
    md.run(8, "RIGHT")
    v0 = vx(md)
    n = next((i for i in range(1, 30) if md.run(1, "LEFT") and vx(md) < 0), 99)
    conf(v0 > 0 and not no_ar(md) and n <= 2, f"virada no chão: de {v0} a negativo em {n} quadros")


def sair_da_beirada(md):
    """Anda à direita até sair do chão (beirada da SavageC1). Devolve o y do chão."""
    y = xm2.pos(md)[1]
    for _ in range(60):
        md.run(1, "RIGHT")
        if no_ar(md):
            return y
        y = xm2.pos(md)[1]
    raise AssertionError("não achou a beirada")


def caso_coyote(md, s):
    for atraso, deve in ((2, True), (12, False)):
        md.load_state(s)
        y0 = sair_da_beirada(md)
        md.run(atraso, "RIGHT")
        n0 = mv(md, MV_NCOY)
        md.run(6, "RIGHT", "C")
        ymin = y0
        for _ in range(30):
            md.run(1, "RIGHT", "C")
            ymin = min(ymin, xm2.pos(md)[1])
        subiu = y0 - ymin
        if deve:
            conf(subiu >= 40, f"coyote: C {atraso} quadros depois de sair da beirada pula ({subiu} px acima do chão)")
        elif not ORIG:
            conf(subiu <= 2 and mv(md, MV_NCOY) == n0,
                 f"coyote: C {atraso} quadros depois não pula ({subiu} px)")


def pouso(md, s, ate):
    """Pula segurando C 10 quadros, solta; devolve o quadro (desde o pulo) em que pousa."""
    md.load_state(s)
    md.run(10, "C")
    for i in range(10, ate):
        md.run(1)
        if not no_ar(md):
            return i
    raise AssertionError("não pousou")


def caso_buffer(md, s):
    L = pouso(md, s, 200)
    for antes, deve in ((4, True), (16, False)):
        md.load_state(s)
        md.run(10, "C")
        md.run(L - antes - 10)
        nb = md.r16(MV_NBUF)
        md.run(2, "C")
        md.run(antes - 2 + 1)
        y0 = xm2.pos(md)[1]
        ymin = y0
        for _ in range(40):
            md.run(1)
            ymin = min(ymin, xm2.pos(md)[1])
        subiu = y0 - ymin
        if deve:
            conf(subiu >= 10, f"buffer: C {antes} quadros antes de pousar pula ao pousar ({subiu} px)")
        elif not ORIG:
            conf(subiu <= 2 and md.r16(MV_NBUF) == nb, f"buffer: C {antes} quadros antes não pula ({subiu} px)")


def altura(md, s, segura):
    md.load_state(s)
    y0 = xm2.pos(md)[1]
    ymin = y0
    for i in range(segura + 90):
        md.run(1, *(["C"] if i < segura else []))
        ymin = min(ymin, xm2.pos(md)[1])
    return y0 - ymin


def caso_corte(md, sb, sm):
    for nome, s, toque_orig, cheio in (("Beast", sb, 36, 124), ("Magneto", sm, 74, 206)):
        t, h = altura(md, s, 1), altura(md, s, 80)
        conf(t <= toque_orig * 0.75 and h >= cheio - 4,
             f"pulo variável {nome}: toque {t} px (original {toque_orig}), segurado {h} px")
    if ORIG:
        return
    # regressão da v0.5 ("todos pulam menos", em teste): o corte valia em qualquer ponto da subida e um aperto
    # normal (8-20 quadros) perdia 10-30% da altura. Agora só toque curto corta; 8+ quadros = alturas da v0.4
    for nome, s, ref in (("Beast", sb, {8: 85, 12: 95, 16: 111}), ("Magneto", sm, {8: 103, 12: 118, 16: 132})):
        alt = {q: altura(md, s, q) for q in ref}
        conf(all(abs(alt[q] - ref[q]) <= 2 for q in ref),
             f"pulo de aperto normal {nome}: {alt} (v0.4 {ref})")


def duplo(md, quando, tres):
    """Aperta C (2 quadros) e diz se saiu um pulo duplo: vy cai 300+ num quadro (impulso para cima)."""
    vy = s16(md.r16(P1 + 0x18))
    saiu = False
    for i in range(6):
        md.run(1, *(["C"] if i < 2 else []))
        v = s16(md.r16(P1 + 0x18))
        saiu |= no_ar(md) and v < vy - 300
        vy = v
    return saiu


def caso_duplo(md, tres):
    """Pulo duplo a qualquer momento no ar (MOV_DUPLO_LIVRE; o original só numa janela de vy): começo, topo e
    perto do chão de um pulo, depois de cair da beirada e depois da esquiva/dash no ar. Um só por pulo."""
    for c in (xm2.NIGHTCRAWLER, xm2.PSYLOCKE, xm2.WOLVERINE):
        s = preparar(md, c)
        # referência: C por 3 quadros (pulo curto); topo e pouso
        md.load_state(s)
        md.run(3, "C")
        topo = pousa = None
        for i in range(3, 120):
            md.run(1)
            if topo is None and s16(md.r16(P1 + 0x18)) >= 0:
                topo = i
            if not no_ar(md):
                pousa = i
                break
        r = {}
        for nome, t in (("começo", 5), ("topo", topo), ("perto do chão", pousa - 3)):
            md.load_state(s)
            md.run(3, "C")
            md.run(t - 3)
            r[nome] = duplo(md, t, tres)
        # um só por pulo: depois do duplo, outro C não dá outro
        md.load_state(s)
        md.run(3, "C")
        md.run(2)
        um = duplo(md, 5, tres)
        md.run(4)
        r["só um"] = um and not duplo(md, 0, tres)
        # caindo da beirada (sem pular), depois da janela do coyote
        md.load_state(s)
        sair_da_beirada(md)
        md.run(10, "RIGHT")
        r["caindo da beirada"] = duplo(md, 0, tres)
        # depois da esquiva (Y) / dash (toque duplo) no ar
        md.load_state(s)
        md.run(3, "C")
        md.run(2)
        if tres:
            md.run(2, "RIGHT")
            md.run(3)
            md.run(1, "RIGHT")
        else:
            md.run(1, "Y")
        md.run(DASH_QUADROS + 1)
        r["depois do dash"] = duplo(md, 0, tres)
        conf(all(r.values()), f"pulo duplo livre {xm2.NOME_XMEN[c]}: {r}")


W_GRAB = 0x197116                # Wolverine_StateGrab: liga +6 $2000 (escalando); com +$C0 & 3 = 0 fica parado nele
W_CONTROL = 0x1F0A94             # XPlayer_StateControl


def caso_escalada(md, sw):
    """Regressão da v0.5 (vista em teste, Sibéria): Wolverine em StateControl com +6 $2000 (escalando) afundava 19 px
    no piso e nunca pousava. (1) escalando com um "ataque" marcado e direção segura: o cancelamento não tira
    do estado de escalada; (2) estado livre com $2000 ligado: o mod desliga e ele pousa."""
    md.load_state(sw)
    md.write(P1 + 0xC0, b"\0\0")
    md.write(P1 + 0x5C, W_GRAB.to_bytes(4, "big"))
    md.run(2)
    md.write(MV + 8, b"\x01\x30")                # ataque marcado há $30 quadros (como um B no quadro da agarrada)
    md.run(30, "RIGHT")
    st = md.r32(P1 + 0x5C)
    md.run(1, "Y")
    md.run(4)
    conf(st == W_GRAB and md.r32(P1 + 0x5C) == W_GRAB,
         f"escalando: direção e Y não tiram da escalada (estado {st:#x}, depois do Y {md.r32(P1 + 0x5C):#x})")
    md.load_state(sw)
    y = xm2.pos(md)[1]
    md.write(P1 + 6, (md.r16(P1 + 6) | 0x2000).to_bytes(2, "big"))
    md.run(10, "C")                               # pula com o bit ligado (v0.5: nunca mais pousava)
    md.run(60)
    conf(not no_ar(md) and not md.r16(P1 + 6) & 0x2000 and abs(xm2.pos(md)[1] - y) <= 1,
         f"livre com +6 $2000: pousa (no ar {no_ar(md)}, +6 {md.r16(P1 + 6):#x}, y {xm2.pos(md)[1]}, chão {y})")


def caso_dash(md, s, tres):
    # disparo: Y (6 botões) ou toque duplo (3 botões); virado para a direita
    def dispara(md, d="RIGHT", y_dir=None):
        if tres:
            md.run(2, d)
            md.run(3)
            md.run(1, d)
        else:
            md.run(1, "Y", *([y_dir] if y_dir else []))

    md.load_state(s)
    md.run(3, "RIGHT")
    md.run(10)
    x0, y0 = xm2.pos(md)
    n0 = ndash(md)
    dispara(md)
    inv, ativo, olha, quadro = [], [], [], []
    for _ in range(DASH_QUADROS + 4):
        inv.append(md.r16(P1 + 0x6A))
        ativo.append(mv(md, MV_DASH))
        olha.append(md.r8(P1 + 0x2E) & 0x10)
        quadro.append(md.r8(P1 + 0x2F))
        md.run(1)
    dx = xm2.pos(md)[0] - x0
    nome = "toque duplo" if tres else "Y, para trás"
    faixa = (60, 90) if tres else (-90, -55)
    conf(ndash(md) == n0 + 1 and faixa[0] <= dx <= faixa[1], f"dash ({nome}): {dx:+} px em {DASH_QUADROS + 4} quadros")
    if not ORIG and not tres:
        q = quadro[:DASH_QUADROS - 1]
        conf(not any(olha) and len(set(q)) == 1 and vx(md) == 0,
             f"esquiva: olhando para a frente ({set(olha)}), quadro fixo {set(q)}, para no fim (vx {vx(md)})")
    if not ORIG:
        conf(min(inv[:DASH_QUADROS - 1]) >= 1 and max(inv) <= DASH_INVUL,
             f"dash: invencível (+$6A) nos {DASH_QUADROS - 1} primeiros quadros ({inv[:DASH_QUADROS]})")
        # recarga: logo depois não sai; depois de DASH_RECARGA quadros sai
        md.run(4)
        n1 = ndash(md)
        dispara(md)
        md.run(6)
        n2 = ndash(md)
        md.run(DASH_RECARGA + 4)
        dispara(md, "LEFT", "LEFT")
        md.run(2)
        conf(n2 == n1 and ndash(md) == n1 + 1 and vx(md) < 0,
             f"dash: recarga de {DASH_RECARGA} quadros ({n1}->{n2}->{ndash(md)}), segundo dash à esquerda")
        # no ar: reto
        md.load_state(s)
        md.run(12, "C")
        md.run(2)
        dispara(md)                    # o toque duplo leva 6 quadros: mede a partir do dash
        ya = xm2.pos(md)[1]
        ys = []
        for _ in range(DASH_QUADROS - 2):
            md.run(1)
            ys.append(xm2.pos(md)[1])
        conf(max(abs(y - ya) for y in ys) <= 2, f"dash no ar: reto (y {ya} -> {min(ys)}..{max(ys)})")
    # sem dash: um toque só; toque duplo no 6 botões
    md.load_state(s)
    n0 = ndash(md)
    md.run(2, "RIGHT")
    md.run(20)
    md.run(2, "RIGHT")
    md.run(20)
    um = ndash(md) == n0
    if not tres:
        md.run(2, "RIGHT")
        md.run(3)
        md.run(2, "RIGHT")
        md.run(20)
    if not ORIG:
        conf(um and ndash(md) == n0, "sem dash: toques espaçados" + ("" if tres else " e toque duplo no 6 botões"))


def caso_parede(md, tres):
    """Gambit encostado na parede de 1 bloco de SentinelsD1 (x 928-959): o dash não atravessa, no chão
    nem no ar."""
    xm2.com_xmen(md, xm2.GAMBIT, 2)
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)
    md.run(30)
    xm2.teleporte(md, 860, 464, quadros=150)
    md.run(60, "RIGHT")
    x0 = xm2.pos(md)[0]
    n0 = ndash(md)
    xs = []
    for no_ar_ in (False, True):
        md.run(DASH_RECARGA + 10)
        if no_ar_:
            md.run(8, "C")
        if tres:
            md.run(2, "RIGHT")
            md.run(3)
            md.run(3, "RIGHT")
        else:
            md.run(1, "LEFT")              # de costas para a parede: a esquiva (Y) vai para trás
            md.run(3, "Y")
        for _ in range(DASH_QUADROS + 30):
            md.run(1, "RIGHT")
            xs.append(xm2.pos(md)[0])
    if not ORIG:
        conf(ndash(md) == n0 + 2 and max(xs) < 928 and x0 < 928,
             f"dash na parede (x 928): encostado em {x0}, chega a {max(xs)} (chão e ar)")


def caso_cancela(md, s):
    # B e, 5 quadros depois, C: pula
    md.load_state(s)
    md.run(2, "B")
    md.run(4)
    md.run(4, "C")
    pulou = next((i for i in range(12) if md.run(1, "C") and no_ar(md)), None)
    conf(pulou is not None and pulou <= 3, f"cancelar ataque com pulo: no ar {pulou} quadros depois do C (original 9)")
    # B e direção segura: anda antes de o golpe acabar
    md.load_state(s)
    x0 = xm2.pos(md)[0]
    md.run(2, "B")
    andou = next((i for i in range(40) if md.run(1, "RIGHT") and xm2.pos(md)[0] > x0 + 2), 99)
    conf(andou <= 18, f"cancelar ataque andando: anda {andou + 2} quadros depois do B (original ~29)")


def caso_2p(md, tres):
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)
    for _ in range(4):
        md.run(30)
        if xm2.em_fase(md) and md.r8(xm2.VIVOS) == 2 and not no_ar(md, P2):
            break
    md.run(60)
    x0 = xm2.pos(md, P2)[0]
    n0 = ndash(md, 1)
    # 2P pode estar no passo duplo (uma passada a cada 2 VBlanks): apertos de 3 quadros
    if tres:
        md.run(3, "2:LEFT")
        md.run(3)
        md.run(3, "2:LEFT")
    else:
        md.run(3, "2:Y", "2:LEFT")
    md.run(DASH_QUADROS + 4)
    dx = x0 - xm2.pos(md, P2)[0]
    conf(ndash(md, 1) == n0 + 1 and dx >= 40, f"2P: dash do P2 ({dx} px à esquerda)")


def rodar(modo):
    global ORIG
    tres = modo in ("3", "wide3")
    wide = modo.startswith("wide")
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if modo == "orig":
        ORIG, rom = True, str(xm2.ROM_ORIGINAL)
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    xm2.entrar(md)
    sb = preparar(md, xm2.BEAST)
    caso_acel(md, sb)
    caso_coyote(md, sb)
    caso_buffer(md, sb)
    caso_dash(md, sb, tres)
    caso_cancela(md, sb)
    caso_parede(md, tres)
    if not ORIG:
        caso_escalada(md, preparar(md, xm2.WOLVERINE))
    caso_duplo(md, tres)
    if not wide:
        sm = preparar(md, xm2.MAGNETO)
        caso_corte(md, sb, sm)
    if not wide and not ORIG:
        md.reset()
        xm2.entrar(md, dois=True)
        caso_2p(md, tres)


def main():
    modo = sys.argv[2] if len(sys.argv) > 2 else None
    if modo is None:
        rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
        ruins = 0
        for m, pad in (("6", "6"), ("3", "3"), ("wide6", "6"), ("wide3", "3"), ("orig", "6")):
            env = dict(os.environ, XM_PAD=pad)
            r = subprocess.run([sys.executable, __file__, rom, m], env=env)
            ruins += r.returncode != 0
        sys.exit(1 if ruins else 0)
    try:
        rodar(modo)
    except (AssertionError, TimeoutError) as e:
        FALHAS.append(str(e))
        print(f"FALHOU: {e}")
    if FALHAS:
        print(f"FALHOU ({modo}): {len(FALHAS)} item(ns)")
        sys.exit(1)
    print(f"OK ({modo})")


if __name__ == "__main__":
    main()
