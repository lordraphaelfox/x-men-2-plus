"""v0.15: poderes do Magneto. Voo num segundo pulo segurado (C apertado no ar) e bola (A) até a borda da vista,
no chão, no ar e voando.

- o C do pulo, curto ou preso até pousar, nunca voa; sair da beirada com C preso também não; A no ar não voa;
- C de novo no ar, seguro: voa nas 8 direções; soltou, cai; C perto do chão continua virando pulo ao pousar (buffer);
- bola no chão: com A seguro chega às duas bordas da vista (e ao alto), com a câmera parada e no canto da fase;
  soltar o A antes estoura ali;
- bola voando: nas direções da mira, sem parar o voo (vy não cai, continua respondendo ao direcional), com
  animação em todos os quadros, e chega às bordas; tiro B e esquiva com a bola fora; soltar C com a bola; pousar;
- 2P: o Magneto no controle 2 (e no 1) voa e joga a bola até a borda;
- Wide: a explosão na margem quebra bloco (BaniMazaB2), como no meio da tela.
Rodar: python teste_magneto.py [ROM]. Sem modo roda 6 botões, 3 botões, Wide 6, Wide 3 e 2P nos dois
núcleos, cada um num processo.
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P1, P2 = xm2.P1, xm2.P2
BOLA = 0xFFE7AC                     # bomba de fluxo (objeto único)
HOVER = 0x1CD732                    # Tbl_MagnetoAnim
BORDA = 8                           # BOLA_BORDA do main.asm
FALHAS = []
s16 = xm2._s16


def conf(ok, msg):
    print(("ok    " if ok else "FALHA ") + msg)
    if not ok:
        FALHAS.append(msg)


def no_ar(md, p=P1):
    return bool(md.r16(p + 4) & 0x1000)


def voando(md, p=P1):
    return md.r32(p + 0x44) & 0xFFFFFF == HOVER and no_ar(md, p)


def bola(md):
    """(x, y) na tela da bola que voa (fase 0), ou None."""
    if not md.r16(BOLA + 4) & 0x8000 or md.r8(BOLA + 0x100) != 0:
        return None
    return (s16((md.r32(BOLA + 8) >> 8) & 0xFFFF) - md.r16(xm2.CAM_X), s16((md.r32(BOLA + 12) >> 8) & 0xFFFF) - md.r16(xm2.CAM_Y))


def preparar(md, cena=25):
    xm2.com_xmen(md, xm2.MAGNETO, cena)
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)    # invencível
    md.run(120)
    return md.save_state()


def decola(md, pre="", q=20):
    md.run(q, pre + "C")
    md.run(3)
    md.run(30, pre + "C")


def joga(md, *seguro, ate=400, p=P1):
    """Segura os botões até a bola sair e parar de voar: posições na tela, quadro a quadro."""
    pos, anims = [], []
    for _ in range(ate):
        md.w16(p + 0x6A, 30)                        # ninguém acerta: golpe no Magneto solta a bola (do jogo)
        md.run(1, *seguro)
        anims.append(md.r32(p + 0x44) & 0xFFFFFF)
        b = bola(md)
        if b:
            pos.append(b)
        elif pos:
            break
    return pos, anims


def caso_pulo(md, s):
    for segura in (1, 4, 10, 20, 40, 62, 80, 125):
        md.load_state(s)
        y0 = ymin = xm2.pos(md)[1]
        voo = 0
        for i in range(170):
            md.run(1, *(("C",) if i < segura else ()))
            voo += voando(md)
            ymin = min(ymin, xm2.pos(md)[1])
        conf(not voo and xm2.pos(md)[1] == y0 and not no_ar(md), f"pulo com C por {segura} quadros: {y0 - ymin} px, sem voo")
    md.load_state(s)
    for i in range(160):                            # SavageC1: a beirada fica em x ~479
        md.run(1, "C", "RIGHT") if i > 2 else md.run(1, "C")
        if voando(md):
            break
    conf(i == 159 and xm2.pos(md)[0] > 490, f"C preso do pulo até sair andando da beirada (x {xm2.pos(md)[0]}): não voa")
    md.load_state(s)
    md.run(20, "C")
    voo = 0
    for _ in range(90):
        md.run(1, "A")
        voo += voando(md)
    conf(not voo and not no_ar(md), f"A no ar não voa ({voo} quadros), cai no chão")


def caso_voo(md, s):
    for q in (3, 20, 70):
        md.load_state(s)
        decola(md, q=q)
        conf(voando(md), f"segundo C, {q} quadros depois do pulo: voa")
    md.load_state(s)
    decola(md)
    r = {}
    for n, b, dx, dy in (("cima", ("UP",), 0, -1), ("direita", ("RIGHT",), 1, 0), ("baixo", ("DOWN",), 0, 1),
                         ("esquerda", ("LEFT",), -1, 0), ("cima-dir", ("UP", "RIGHT"), 1, -1),
                         ("baixo-esq", ("DOWN", "LEFT"), -1, 1), ("cima-esq", ("UP", "LEFT"), -1, -1),
                         ("baixo-dir", ("DOWN", "RIGHT"), 1, 1)):
        md.run(20, "C")
        a = xm2.pos(md)
        md.run(20, "C", *b)
        z = xm2.pos(md)
        d = r[n] = (z[0] - a[0], z[1] - a[1])
        r[n + " ok"] = all(v * w > 15 if w else abs(v) < 8 for v, w in zip(d, (dx, dy)))
    conf(all(v for k, v in r.items() if k.endswith("ok")), f"8 direções em 20 quadros: {[v for k, v in r.items() if not k.endswith('ok')]}")
    y = xm2.pos(md)[1]
    md.run(25)
    conf(not voando(md) and xm2.pos(md)[1] > y + 20, f"soltou C: cai {xm2.pos(md)[1] - y} px em 25 quadros")
    # buffer: C a 4 quadros do pouso ainda é pulo
    md.load_state(s)
    md.run(20, "C")
    t = next(i for i in range(200) if md.run(1) and False or not no_ar(md))
    for antes in (2, 4, 6):
        md.load_state(s)
        md.run(20, "C")
        md.run(t + 1 - antes)
        y = xm2.pos(md)[1]
        md.run(3, "C")
        sobe = 0
        for _ in range(45):
            md.run(1)
            sobe = max(sobe, y - xm2.pos(md)[1])
        conf(sobe > 25, f"C {antes} quadros antes do pouso: pula ao pousar ({sobe} px)")


def caso_bola_chao(md, s, esq, dir_, onde):
    for nome, vira, alvo in (("direita", "RIGHT", dir_ - BORDA), ("esquerda", "LEFT", esq + BORDA)):
        md.load_state(s)
        md.run(3, vira)
        md.run(60)
        x0 = xm2.pos(md)
        pos, _ = joga(md, "A")
        if pos and (pos[0][0] - alvo) * (1 if nome == "direita" else -1) >= 0:
            conf(len(pos) <= 2, f"{onde}: encostado na borda {nome}: a mão já está fora da vista, estoura ali mesmo")
            continue
        conf(bool(pos) and abs(pos[-1][0] - alvo) <= 8 and (xm2.pos(md)[0] == x0[0]),
             f"{onde}: bola no chão para a {nome}: tela x {pos[0][0] if pos else None} -> {pos[-1][0] if pos else None} (borda {alvo})")
        conf(md.r8(BOLA + 0x100) == 1, "  na borda começa a estourar")
    md.load_state(s)
    pos, _ = joga(md, "A", "UP")
    conf(bool(pos) and pos[-1][1] <= BORDA + 4, f"{onde}: bola para cima chega a y {pos[-1][1] if pos else None}")
    md.load_state(s)
    md.w16(P1 + 0x6A, 60)
    md.run(12, "A")
    voava = bola(md)
    pos, _ = joga(md, ate=3)
    conf(voava and len(pos) <= 2 and md.r8(BOLA + 0x100) == 1, f"{onde}: soltou o A: a bola para na hora ({len(pos)} quadros)")
    fases = set()
    for _ in range(140):
        md.run(1)
        if md.r16(BOLA + 4) & 0x8000:
            fases.add(md.r8(BOLA + 0x100))
    conf(3 in fases and not md.r16(BOLA + 4) & 0x8000, f"{onde}: explode e some (fases {sorted(fases)})")


def caso_bola_voo(md, s, esq, dir_):
    for nome, vira, alvo in (("direita", "RIGHT", dir_ - BORDA), ("esquerda", "LEFT", esq + BORDA)):
        md.load_state(s)
        decola(md)
        md.run(6, "C", vira)
        md.run(90, "C")
        y0 = xm2.pos(md)[1]
        pos, an = joga(md, "C", "A")
        conf(bool(pos) and abs(pos[-1][0] - alvo) <= 8, f"voando: bola para a {nome} chega a x {pos[-1][0] if pos else None} (borda {alvo})")
        conf(voando(md) and abs(xm2.pos(md)[1] - y0) <= 4 and 0 not in an,
             f"  continua no ar (y {y0} -> {xm2.pos(md)[1]}), sem quadro sem animação ({an.count(0)})")
    # mira nas 8 direções, voando para lá: ângulo em graus << 8
    for b, graus in ((("UP",), 90), (("DOWN",), 270), (("UP", "RIGHT"), 45), (("DOWN", "RIGHT"), 315),
                     (("UP", "LEFT"), 135), (("DOWN", "LEFT"), 225), (("RIGHT",), 0), (("LEFT",), 180)):
        md.load_state(s)
        decola(md)
        md.run(10, "C", *b)
        a = xm2.pos(md)
        ar = 0
        for _ in range(25):
            md.run(1, "C", "A", *b)
            ar += no_ar(md) and md.r32(P1 + 0x44) != 0
        z = xm2.pos(md)
        g = md.r32(BOLA + 0x92) >> 8
        # para cima a mão (121 px acima do pé) pode já estar na borda do alto: aí ela estoura ali mesmo
        alto = md.r8(BOLA + 0x100) == 1 and (md.r32(BOLA + 12) >> 8) - md.r16(xm2.CAM_Y) < 24
        conf((bola(md) or 0 < graus < 180 and alto) and g == graus and ar == 25 and abs(z[0] - a[0]) + abs(z[1] - a[1]) > 40,
             f"voando com {'+'.join(b)}: bola a {g} graus, voo anda {(z[0] - a[0], z[1] - a[1])} em 25 quadros")
    # a bola fora não prende: tiro B, esquiva, soltar C, pousar
    md.load_state(s)
    decola(md)
    md.run(20, "C", "A")
    globo = 0
    for i in range(30):
        md.run(1, "C", "A", *(("B",) if i < 3 else ()))
        globo |= md.r32(0xFFE8AE)
    conf(globo and bola(md) and voando(md), "tiro B com a bola fora: sai o globo, a bola segue e ele volta a voar")
    if os.environ.get("XM_PAD") != "3":
        md.load_state(s)
        decola(md)
        md.run(12, "C", "A")
        md.run(2, "C", "A", "Y")
        dash = md.r8(0xFFFEC3)
        md.run(20, "C", "A")
        conf(dash and bola(md) and voando(md), "esquiva no fim do gesto: a bola segue e o voo volta")
        md.load_state(s)
        decola(md)
        md.run(16, "C", "A")
        md.run(2, "C", "A", "Y")
        dash = md.r8(0xFFFEC3)
        md.run(16, "C", "A")
        conf(dash and bola(md) and voando(md), "esquiva voando com a bola fora: a bola segue e o voo volta")
    md.load_state(s)
    decola(md)
    md.run(20, "C", "A")
    for _ in range(30):
        md.run(1, "A")
        b = bola(md)
        conf(b is not None, "soltou só o C: a bola segue") if _ == 12 else None
    md.run(120)
    conf(not no_ar(md) and not md.r16(BOLA + 4) & 0x8000, "soltou tudo: pousou e a bola acabou")
    # bola no pulo, sem voar; e A preso ao pousar no meio do gesto
    md.load_state(s)
    md.run(30, "C")
    pos, _ = joga(md, "A")
    conf(len(pos) > 50, f"bola no meio do pulo, sem voar ({len(pos)} quadros)")
    md.load_state(s)
    md.run(20, "C")
    t = next(i for i in range(200) if md.run(1) and False or not no_ar(md))
    md.load_state(s)
    md.run(20, "C")
    md.run(t - 1)
    pos, _ = joga(md, "A")
    conf(len(pos) > 50 and not no_ar(md), f"A a 2 quadros do pouso: a bola sai no chão ({len(pos)} quadros)")
    n = md.r16(xm2.QUADRO_FASE)
    md.run(60)
    conf((md.r16(xm2.QUADRO_FASE) - n) & 0xFFFF >= 55, "o laço da fase segue andando")


def caso_bloco(md):
    """BaniMazaB2, bloco (40, 21), quebrável: estouro com ele na margem esquerda do Wide."""
    preparar(md, 19)
    xm2.teleporte(md, 1404, 712, quadros=60)
    mapa, linhas = md.r32(0xFFC77C) & 0xFFFFFF, md.r32(0xFFC78E) & 0xFFFFFF
    a = mapa + 2 * (md.r16(linhas + 2 * 21) + 40)
    antes = md.r16(a)
    md.run(2)
    for _ in range(40):
        md.run(1, "A")
        if bola(md):
            break
    for _ in range(140):
        md.run(1)
        if md.r8(BOLA + 0x100) in (1, 2):           # parada, antes do estouro: põe em cima do bloco
            md.write(BOLA + 8, ((40 * 32 + 16) << 8).to_bytes(4, "big"))
            md.write(BOLA + 12, ((21 * 32 + 16) << 8).to_bytes(4, "big"))
        if md.r8(BOLA + 0x100) == 3:
            break
    x, col = 40 * 32 + 16 - md.r16(xm2.CAM_X), md.r16(xm2.CAM_X) >> 5
    md.run(5)
    conf(col > 40 and x > -40 and md.r16(a) != antes,
         f"Wide: bloco na margem (tela x {x}) quebra com a explosão: ${antes:04X} -> ${md.r16(a):04X}")


def caso_2p(md, esq, dir_):
    for p, pre, outro in ((P2, "2:", P1), (P1, "", P2)):
        cp, co = (xm2.P2_CHAR, xm2.P1_CHAR) if p == P2 else (xm2.P1_CHAR, xm2.P2_CHAR)
        for q, ch, c in ((p, cp, xm2.MAGNETO), (outro, co, xm2.BEAST)):
            md.w8(ch, c)
            md.write(q, xm2.CLASSE_XMEN[c].to_bytes(4, "big"))
        xm2.ir_para_cena(md, 25)
        md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)
        md.run(150)
        nome = f"2P, Magneto no controle {2 if p == P2 else 1}"
        conf(md.r8(xm2.VIVOS) == 2 and md.r8(cp) == 6 and not no_ar(md, p), f"{nome}: em campo")
        md.run(20, pre + "C")
        voo = voando(md, p)
        md.run(4)
        md.run(50, pre + "C", *(("2:A",) if p == P1 else ("A",)))      # o A do outro não interfere
        conf(not voo and voando(md, p), f"{nome}: só voa no segundo C")
        pos, an = joga(md, pre + "C", pre + "A", p=p)
        x = pos[-1][0] if pos else None
        conf(bool(pos) and (abs(x - dir_ + BORDA) <= 8 or abs(x - esq - BORDA) <= 8) and voando(md, p) and 0 not in an,
             f"{nome}: bola voando chega à borda (x {pos[0][0] if pos else None} -> {x}) e ele segue no ar")
        md.run(200)
        conf(not md.r16(BOLA + 4) & 0x8000 and not no_ar(md, p), f"{nome}: soltou: pousa e a bola acaba")


def rodar(modo):
    wide = modo.startswith("wide")
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    dois = modo.endswith("2p")
    xm2.entrar(md, dois=dois)
    esq, dir_ = (-40, 360) if wide else (0, 320)
    if wide:
        assert md.r16(xm2.WS_M) == 40, "Wide não detectado no boot"
    if dois:
        caso_2p(md, esq, dir_)
        return
    s = preparar(md)
    caso_pulo(md, s)
    caso_voo(md, s)
    caso_bola_chao(md, s, esq, dir_, "SavageC1")
    caso_bola_voo(md, s, esq, dir_)
    caso_bola_chao(md, preparar(md, 2), esq, dir_, "SentinelsD1 (canto esquerdo da fase)")
    caso_bola_chao(md, preparar(md, 4), esq, dir_, "SentinelsB1 (elevador)")
    caso_bola_chao(md, preparar(md, 29), esq, dir_, "SavageA2 (canto direito da fase)")
    if wide:
        caso_bloco(md)


def main():
    modo = sys.argv[2] if len(sys.argv) > 2 else None
    if modo is None:
        rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
        ruins = 0
        for m, pad in (("6", "6"), ("3", "3"), ("wide6", "6"), ("wide3", "3"),
                       ("2p", "6"), ("wide2p", "6")):
            print(f"--- {m}", flush=True)
            ruins += subprocess.run([sys.executable, __file__, rom, m], env=dict(os.environ, XM_PAD=pad)).returncode != 0
        sys.exit(1 if ruins else 0)
    try:
        rodar(modo)
    except (AssertionError, TimeoutError, StopIteration) as e:
        FALHAS.append(str(e))
        print(f"FALHOU: {type(e).__name__} {e}")
    print(f"FALHOU ({modo}): {len(FALHAS)} item(ns)" if FALHAS else f"OK ({modo})")
    sys.exit(1 if FALHAS else 0)


if __name__ == "__main__":
    main()
