"""Quem entra em campo fica na mesma profundidade de quem estava (bug da v0.16: sumia atrás do cenário).

A fase liga a prioridade do sprite do jogador (+$2E bit 2, na frente do plano A) ao pôr os jogadores no começo
(NA_FRENTE) ou num gatilho (fim da AvalonB2, Tusk). O Init do X-Men novo a zera. Confere, no objeto, na lista de
desenho e nos atributos da tabela de sprites, que nada muda depois de:
- troca no começo e no meio de cada uma das 22 fases depois da Sibéria, 1P, com todos os X-Men (Magneto
  saindo e entrando, da cena 18 em diante);
- morte do único jogador e volta; 2P entrando com START; troca dos dois em 2P; morte em 2P e volta;
- 2P com cada um numa profundidade: a troca não copia a do parceiro;
- AvalonB2: a prioridade ligada pelo gatilho do BigAcolyte, e as fases de fundo (bit 0) continuam com 0.
Rodar: python teste_prioridade.py [ROM]. Um modo só: teste_prioridade.py ROM MODO. Sai 0 se passou.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P1, P2 = xm2.P1, xm2.P2
NOS, TILE1, TILE2, NTILES = 0xFFEEB4, 0xFFC64E, 0xFFC64C, 0xFFC64A     # g_DrawNodes, g_P1VramTile, g_P2VramTile, g_PlayerTiles
NA_FRENTE = {6, 19, 23, 35, 37, 39, 43}     # *_PlacePlayers / *_InstallHooks que ligam o bit (disasm)
FASES = [c for c in xm2.FASES if c]
XP_ABERTA, SAT = 0xFFFEA5, 0xF000
FALHAS = []
N = [0]


def conf(ok, msg):
    N[0] += 1
    if not ok:
        print("FALHA " + msg, flush=True)
        FALHAS.append(msg)


def frente(md, p=P1):
    """(bit do objeto, bit da lista de desenho, prioridades dos sprites dele na tabela)."""
    bit = md.r8(p + 0x2E) >> 2 & 1
    no = md.r16(p + 0x88)
    lista = None if no > 29 else int(not md.r16(NOS + 0x14 * no + 0x10) & 0x400)
    base, n = md.r16(TILE1 if p == P1 else TILE2), md.r16(NTILES)
    t, i, attr = md.vram()[SAT:SAT + 640], 0, set()     # a que a VDP desenha: a da RAM pode estar pela metade
    for _ in range(80):
        a = t[8 * i + 4] << 8 | t[8 * i + 5]
        if base <= a & 0x7FF < base + n:
            attr.add(a >> 15)
        i = t[8 * i + 3]
        if not i:
            break
    return bit, lista, attr


def igual(md, esp, msg, p=P1):
    """Objeto e lista com `esp`, e os sprites vistos em 12 quadros só com essa prioridade."""
    vistos, bits = set(), set()
    for _ in range(12):
        md.run(1)
        b, l, a = frente(md, p)
        bits.add((b, l))
        vistos |= a
    conf(bits == {(esp, esp)} and vistos == {esp}, f"{msg}: objeto/lista {sorted(bits)}, sprites {vistos}, esperado {esp}")


def inteiro(md):
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) | 0x200)        # invencível
    for p, c in ((P1, xm2.P1_CHAR), (P2, xm2.P2_CHAR)):
        if md.r8(c) != 0xFF:
            md.w16(p + xm2.O_VIDA, 0x700)
    for i in range(7):
        md.w16(0xFFFE82 + 2 * i, 0x700)


AGUA_FERE = 0xFFC5EC           # g_WaterHurts: a água da SavageA2/A3 sobe e fere sem parar, e quem apanha não troca


def libera(md, p, i):
    """Sem dano, piscada nem espera: aqui só interessa a profundidade (a regra de liberar é do teste_troca)."""
    md.w16(p + 0x6A, 0x8000)                    # nem piscando (> 0) nem levando golpe (0)
    md.w16(p + 6, md.r16(p + 6) & ~0x40)
    md.w16(p + xm2.O_VIDA, 0x700)
    md.w16(0xFFFE9C + 2 * i, 0)             # XP_VIDAANT: perder vida não conta como dano
    md.w8(0xFFFE98 + i, 30)
    if md.r16(xm2.CENA) in (29, 31):
        md.w8(AGUA_FERE, 0)


def chao(md, p=P1, i=0):
    """Espera pousar."""
    seguidos = 0
    for _ in range(900):
        libera(md, p, i)
        md.run(1)
        seguidos = 0 if md.r16(p + 4) & 0x1000 else seguidos + 1
        if seguidos > 10:
            return True
    return False


def escolhe(md, alvo, p2):
    """Como o xm2.escolher, liberando a troca a cada tentativa."""
    pre, char = ("2:", xm2.P2_CHAR) if p2 else ("", xm2.P1_CHAR)
    for _ in range(300):
        libera(md, P2 if p2 else P1, int(p2))
        md.run(2, pre + "Z")                    # 2 quadros: em 2P o controle é lido a cada passo duplo
        if md.r8(XP_ABERTA) == 1:
            break
        md.run(2)
    else:
        p = P2 if p2 else P1
        print("  não abriu: estado %06x +4 %04x +6 %04x vx %04x +6A %04x parado %d fade %d fim %d hud %d pausa %08x pos %s" % (
            md.r32(p + 0x5C), md.r16(p + 4), md.r16(p + 6), md.r16(p + 0x16), md.r16(p + 0x6A), md.r8(0xFFFE98 + p2),
            md.r8(0xFFC7FE), md.r16(xm2.CENA_FIM), md.r8(0xFFE229), md.r32(0xFFC904), xm2.pos(md, p)))
    for _ in range(8):
        if md.r8(0xFFFEA6) == alvo:
            break
        md.run(2, pre + "Z", pre + "RIGHT")
        md.run(2, pre + "Z")
    md.run(4)
    return md.r8(char) == alvo


def troca(md, alvo, msg, p2=False):
    p = P2 if p2 else P1
    if not chao(md, p, int(p2)):
        conf(False, msg + ": não ficou parado no chão")
        return
    esp, cam, y = frente(md, p)[0], md.r8(p + 0x42), xm2.pos(md, p)[1]
    ok = escolhe(md, alvo, p2)
    conf(ok, msg + ": a troca não aconteceu")
    if ok:
        igual(md, esp, msg, p)
        md.run(30)
        if md.r32(p + 0x76) and md.r32(p + 0x44):      # no mesmo chão (o elevador e a esteira andam)
            conf(md.r8(p + 0x42) == cam or abs(xm2.pos(md, p)[1] - y) > 24, f"{msg}: camada {cam} virou {md.r8(p + 0x42)}")


def matar(md, p=P1):
    md.w16(xm2.PROGRESSO, md.r16(xm2.PROGRESSO) & ~0x200)
    md.w16(p + xm2.O_VIDA, 0)
    md.write(p + 0x5C, (0x1F0334).to_bytes(4, "big"))
    md.w16(p + 0x6A, 40000)
    for _ in range(500):
        md.run(1)
        if md.r8(XP_ABERTA) == 1:
            return True
    return False


def confirma(md, pre=""):
    md.run(5)
    for _ in range(20):
        md.run(2, pre + "B")
        md.run(3)
        if md.r8(XP_ABERTA) != 1:
            break


def um(cenas):
    md = xm2.abrir(None, **({"nucleo": xm2.NUCLEO_WIDE} if os.environ.get("XT_WIDE") else {}))
    xm2.entrar(md)
    for k, c in enumerate(cenas):
        nome = xm2.FASES[c]
        mag = c >= xm2.MAGNETO_DESDE
        de = xm2.MAGNETO if mag else k % 6
        xm2.com_xmen(md, de, c)
        inteiro(md)
        esp = int(c in NA_FRENTE)
        chao(md)
        conf(frente(md)[0] == esp, f"{nome}: a fase começa com {frente(md)[0]}, esperado {esp}")
        # começo: Magneto sai, entra cada um; no fim Magneto entra
        ordem = [(de + i) % 6 for i in range(1, 6)] + ([xm2.MAGNETO, k % 6] if mag else [de])
        for a in ordem:
            b = md.r8(xm2.P1_CHAR)
            troca(md, a, f"{nome} {xm2.NOME_XMEN[b]} -> {xm2.NOME_XMEN[a]}")
            inteiro(md)
        # meio: anda e pula para a direita e troca onde parar
        for _ in range(4):
            md.run(50, "RIGHT")
            md.run(20, "RIGHT", "C")
        inteiro(md)
        if chao(md):                # quem caiu num lugar sem chão parado fica para a morte, abaixo
            troca(md, (md.r8(xm2.P1_CHAR) + 1) % 6, f"{nome} no meio x={xm2.pos(md)[0]}")
        # morte e volta
        antes = frente(md)[0]
        if matar(md):
            confirma(md)
            md.run(90)
            igual(md, antes, f"{nome} volta da morte")
        else:
            conf(False, f"{nome}: a fileira da morte não abriu")


def dois(cenas):
    md = xm2.abrir(None, **({"nucleo": xm2.NUCLEO_WIDE} if os.environ.get("XT_WIDE") else {}))
    xm2.entrar(md)
    for k, c in enumerate(cenas):
        nome = xm2.FASES[c]
        if md.r8(xm2.P2_CHAR) != 0xFF:              # o 2P sai, para entrar de novo com START
            md.w16(P2 + 4, 0)
            md.w8(xm2.P2_CHAR, 0xFF)
        xm2.com_xmen(md, xm2.MAGNETO if c >= xm2.MAGNETO_DESDE else k % 6, c)
        inteiro(md)
        chao(md)
        esp = frente(md)[0]
        md.press_until(lambda m: m.r8(XP_ABERTA) == 1, "2:START", 300)
        confirma(md, "2:")
        conf(md.r8(xm2.P2_CHAR) != 0xFF, f"{nome}: o 2P não entrou")
        md.run(60)
        inteiro(md)
        igual(md, esp, f"{nome} 2P entrando", P2)
        livres = [x for x in range(6) if x not in (md.r8(xm2.P1_CHAR), md.r8(xm2.P2_CHAR))]
        troca(md, livres[0], f"{nome} 2P: troca do P1")
        inteiro(md)
        troca(md, livres[1], f"{nome} 2P: troca do P2", True)
        inteiro(md)
        if matar(md, P2):
            confirma(md, "2:")
            md.run(90)
            igual(md, esp, f"{nome} 2P: volta do P2", P2)
        else:
            conf(False, f"{nome}: a fileira da morte do P2 não abriu")
        if c in (2, 11):                            # cada um numa profundidade (fases sem gancho que refaz o bit)
            inteiro(md)
            for p, b in ((P1, 1), (P2, 0)):
                md.w8(p + 0x2E, md.r8(p + 0x2E) & ~4 | 4 * b)
            livres = [x for x in range(6) if x not in (md.r8(xm2.P1_CHAR), md.r8(xm2.P2_CHAR))]
            troca(md, livres[0], f"{nome} 2P: P2 atrás, P1 na frente, troca do P2", True)


def gatilho():
    """AvalonB2: o BigAcolyte põe na frente quem passa de x $19C0; depois de todos passarem de $1A5E ele não
    confere mais, e a troca perdia o bit até o fim da luta."""
    md = xm2.abrir(None)
    xm2.entrar(md)
    xm2.com_xmen(md, xm2.WOLVERINE, 11)
    inteiro(md)
    chao(md)
    conf(frente(md)[0] == 0, "AvalonB2 começa atrás")
    reg, n = md.r32(0xFFC924) & 0xFFFFFF, md.r16(0xFFC928)
    i = next(i for i in range(n) if md.r32(reg + 14 * i) == 0x11938)
    o = md.r32(reg + 14 * i + 10) & 0x1FFFFF
    y = int.from_bytes(md.rom_bytes[o + 4:o + 6], "big")
    print("BigAcolyte em", int.from_bytes(md.rom_bytes[o + 2:o + 4], "big"), y)
    xm2.teleporte(md, 0x1960, y - 20)
    md.run(60)
    for _ in range(300):
        if xm2.pos(md)[0] > 0x1A70:
            break
        md.run(1, "RIGHT")
    md.run(60)
    inteiro(md)
    conf(frente(md)[0] == 1, f"AvalonB2: o gatilho não ligou o bit (x={xm2.pos(md)})")
    troca(md, xm2.GAMBIT, "AvalonB2 depois do gatilho")
    inteiro(md)
    if matar(md):
        confirma(md)
        md.run(90)
        igual(md, 1, "AvalonB2 depois do gatilho, volta da morte")


MODOS = {f"um{i}": (lambda i=i: um(FASES[i::4])) for i in range(4)}
MODOS.update({f"dois{i}": (lambda i=i: dois(FASES[i::4])) for i in range(4)})
MODOS["gatilho"] = gatilho


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if len(sys.argv) > 2:
        sys.argv[1] = rom
        MODOS[sys.argv[2]]()
        print(f"{sys.argv[2]}: {N[0]} conferências, {len(FALHAS)} falhas")
        return 1 if FALHAS else 0
    casos = [(m, w) for w in ("", "1") for m in MODOS if not (w and m == "gatilho")]

    def roda(c):
        amb = dict(os.environ, XT_WIDE=c[1])
        r = subprocess.run([sys.executable, __file__, rom, c[0]], env=amb, capture_output=True, text=True, timeout=1500)
        return c, r
    ruim = 0
    with ThreadPoolExecutor(6) as ex:
        for (m, w), r in ex.map(roda, casos):
            print(f"[{m}{' wide' if w else ''}]\n" + (r.stdout + (r.stderr[-800:] if r.returncode else "")).strip())
            ruim += r.returncode != 0
    print("OK" if not ruim else f"{ruim} modo(s) com falha")
    return 1 if ruim else 0


if __name__ == "__main__":
    sys.exit(main())
