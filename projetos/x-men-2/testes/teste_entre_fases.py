"""Passagens de fase sem a tela de seleção vazia (polimento depois da v0.7).

Entre as fases o jogo roda uma cena Cerebro. As de mundo (1, 8, 18, 24, 34) e o FinalText (44) têm
texto (briefing / história); as `PlayerSelect` (3, 5, 10, 12, ...) e a Cerebro Clone (38, roteiro 0) são só a
tela de seleção, que no passo 5
já passava sozinha, mas ainda piscava vazia. Com o mod, a cena vazia não chega a rodar:

- em cada passagem sem história: nenhum quadro com a cena de seleção (`g_SceneIndex`) nem com o gancho de
  quadro do Cerebro (`g_SceneFrameHook` = Cerebro_FrameHook $064E9C), e o contador de puladas sobe 1;
- nas que têm história: a cena Cerebro aparece, com roteiro de texto (`g_SceneVar3B14` != 0) e tela acesa;
- depois de cada passagem: X-Men de cada jogador igual ao de antes (índice e classe do objeto), pool cheio
  (>= $700; o Magneto a partir da cena 18), vida do objeto = a do pool e o save gravado com a fase nova.

Modos (um processo cada, em paralelo): normal 1P, normal 2P, Wide 1P, Wide 2P. Sai 0/1.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

GANCHO_CENA = 0xFFC972      # g_SceneFrameHook
CEREBRO_GANCHO = 0x064E9C   # Cerebro_FrameHook
ROTEIRO_TEXTO = 0xFFC6EC    # g_SceneVar3B14: roteiro de texto da tela Cerebro (0 = só seleção)
PULADAS = 0xFFFEE4          # word do mod: cenas de seleção vazias puladas
XP_VIDA = 0xFFFE82          # 7 words: vida de cada X-Men no pool
SV_GRAVOU = 0xFFFEB8
SV_ULTCENA = 0xFFFEB4       # última cena gravada pelo SaveTalvez
SND_MUDO = 0xFFE954         # g_SndMute: a AvalonB1 liga até a câmera de abertura acabar
XP_DEMO = 0xFFFEE6          # byte do mod: demonstração rodando (Game_PlayAttractDemo)
DEMO_ATIVA = 0xFFC7E6       # g_DemoActive
MUDOS = []                  # fases que começaram com o som mudo
PASSO = []                  # passo do laço da fase em que o mod já tinha gravado
REG = 0x10                  # registro na SRAM: +0 mágico $5853, +2 cena, +4 P1, +5 P2

# (fase que acaba, cena entre fases ou None, fase seguinte ou None, tem texto)
PASSAGENS = [
    (0, 1, 2, True), (2, 3, 4, False), (4, 5, 6, False), (6, None, 7, False), (7, 8, 9, True),
    (9, 10, 11, False), (11, 12, 13, False), (13, 14, 15, False), (15, 16, 17, False), (17, 18, 19, True),
    (19, 20, 21, False), (21, 22, 23, False), (23, 24, 25, True), (25, 26, 27, False), (27, 28, 29, False),
    (29, 30, 31, False), (31, 32, 33, False), (33, 34, 35, True), (35, 36, 37, False), (37, 38, 39, False),
    (39, 40, 41, False), (41, 42, 43, False), (43, 44, None, True),
]


def registro(md):
    d = md.sram()
    r = d[REG:REG + 6] if len(d) >= REG + 6 else bytes(6)
    return {"mag": r[0] << 8 | r[1], "cena": r[2] << 8 | r[3], "p1": r[4], "p2": r[5]}


def passagem(md, de, meio, prox, texto, dois):
    erros = []
    nome = f"{de}->{meio}->{prox}"
    if md.r16(xm2.CENA) != de:
        xm2.ir_para_cena(md, de)
    md.run(30)
    chars = (md.r8(xm2.P1_CHAR), md.r8(xm2.P2_CHAR))
    if dois and chars[1] == 0xFF:
        return [f"{nome}: o P2 não está em jogo"]
    md.w16(xm2.P1 + xm2.O_VIDA, 0x280)          # pool gasto antes de passar (a passagem enche)
    pul = md.r16(PULADAS)
    md.w16(xm2.CENA_FIM, 1)
    viu_meio = viu_cerebro = viu_texto = False
    acesa = 0
    for i in range(6000):
        md.run(1, *(("B",) if i % 40 < 3 else ()))
        c = md.r16(xm2.CENA)
        cerebro = md.r32(GANCHO_CENA) & 0xFFFFFF == CEREBRO_GANCHO
        if meio is not None and c == meio:
            viu_meio = True
            viu_cerebro |= cerebro
            viu_texto |= md.r32(ROTEIRO_TEXTO) != 0
            if texto and i % 8 == 0 and max(md.image().convert("L").getdata()) > 20:
                acesa += 8
        elif cerebro and c != 44:
            viu_cerebro = True
        if prox is None:
            if acesa >= 120:
                break
        elif c == prox and md.r16(xm2.QUADRO_FASE) < 20:
            # mod ligado desde o 1º quadro jogável: no 1º passo do laço da fase o SaveTalvez (só roda com o
            # mod ligado) já gravou a fase nova, com ou sem o mudo do jogo (AvalonB1)
            md.run_until(lambda m: m.r16(xm2.QUADRO_FASE) >= 1, 4000)
            mudo = md.r8(SND_MUDO)
            MUDOS.append(prox) if mudo else None
            # (o 1º passo do laço pode durar ~15 quadros: carga dentro dele; o mod roda no fim do passo)
            for _ in range(120):
                q, ult = md.r16(xm2.QUADRO_FASE), md.r16(SV_ULTCENA)
                if ult == prox or q >= 2:
                    break
                md.run(1)
            PASSO.append(q)
            if ult != prox or q >= 2:
                erros.append(f"{nome}: mod desligado no 1º passo do laço da fase (laço {q}, última gravada {ult}, "
                             f"mudo {mudo})")
            md.run_until(lambda m: m.r16(xm2.QUADRO_FASE) > 30, 4000)
            break
    else:
        return [f"{nome}: não chegou à fase seguinte (cena {md.r16(xm2.CENA)})"]
    if texto:
        if not (viu_meio and viu_cerebro and viu_texto and acesa >= 60):
            erros.append(f"{nome}: tela com texto não apareceu (cena {viu_meio}, Cerebro {viu_cerebro}, "
                         f"roteiro {viu_texto}, acesa {acesa} quadros)")
    else:
        if viu_meio or viu_cerebro:
            erros.append(f"{nome}: a cena de seleção apareceu (cena {viu_meio}, Cerebro {viu_cerebro})")
        if meio is not None and md.r16(PULADAS) != pul + 1:
            erros.append(f"{nome}: puladas {pul} -> {md.r16(PULADAS)}")
    if prox is None:
        return erros
    agora = (md.r8(xm2.P1_CHAR), md.r8(xm2.P2_CHAR))
    if agora != chars:
        erros.append(f"{nome}: X-Men {chars} -> {agora}")
    for p, c in ((xm2.P1, agora[0]), (xm2.P2, agora[1])):
        if c > 6:
            continue
        if md.r32(p) != xm2.CLASSE_XMEN[c]:
            erros.append(f"{nome}: classe {md.r32(p):#x} não é a do X-Men {c}")
    pool = [md.r16(XP_VIDA + 2 * k) for k in range(7)]
    n = 7 if prox >= xm2.MAGNETO_DESDE else 6
    if min(pool[:n]) < 0x700:
        erros.append(f"{nome}: pool não encheu {[hex(v) for v in pool]}")
    if md.r16(xm2.P1 + xm2.O_VIDA) < 0x700:
        erros.append(f"{nome}: vida do P1 {md.r16(xm2.P1 + xm2.O_VIDA):#x}")
    r = registro(md)
    esperado = {"mag": 0x5853, "cena": prox, "p1": agora[0], "p2": agora[1] if agora[1] <= 6 else 0xFF}
    if r != esperado:
        erros.append(f"{nome}: save {r}, esperado {esperado}")
    return erros


def demos(nome, rom):
    """Sem tocar em nada desde o boot: Sibéria de abertura, logo/título e as demonstrações. O mod não age
    em nenhuma (nada gravado, nenhuma cena pulada) e XP_DEMO cobre toda a cena da demo; depois uma demo
    pulada com START também não grava."""
    md = xm2.abrir_wide(rom) if "wide" in nome else xm2.abrir(rom)
    erros, vistas, quadros_demo, n, antes = [], set(), 0, 0, 0
    for f in range(40000):
        md.run(1)
        ativa = md.r8(DEMO_ATIVA)
        n += ativa and not antes
        antes = ativa
        if ativa:
            quadros_demo += 1
            vistas.add(md.r16(xm2.CENA))
            if not md.r8(XP_DEMO):
                erros.append(f"quadro {md.frame}: demo ativa sem XP_DEMO (cena {md.r16(xm2.CENA)})")
        if md.r16(SV_GRAVOU) or md.r16(PULADAS):
            erros.append(f"quadro {md.frame}: o mod agiu (gravou {md.r16(SV_GRAVOU)}, puladas {md.r16(PULADAS)})")
        if erros or (n >= 4 and not ativa):
            break
    if len(vistas) < 3:
        erros.append(f"só {len(vistas)} demos vistas ({sorted(vistas)}) em {md.frame} quadros")
    # mais uma demo, pulada com START no meio
    if not erros:
        md.run_until(lambda m: m.r8(DEMO_ATIVA) and m.r16(xm2.QUADRO_FASE) > 120, 20000)
        md.press("START", 3)
        for _ in range(600):
            md.run(1)
            if md.r16(SV_GRAVOU):
                erros.append(f"demo pulada: gravou (cena {md.r16(xm2.CENA)})")
                break
        if md.r8(XP_DEMO):
            erros.append("XP_DEMO ficou ligado depois da demo pulada")
    print(f"{nome}: {n} demos, cenas {sorted(vistas)}, {quadros_demo} quadros de demo, quadro {md.frame}")
    assert not erros, f"{nome}: " + "; ".join(erros[:5])
    print(f"{nome}: OK")


def modo(nome, rom):
    if nome.startswith("demos"):
        return demos(nome, rom)
    wide, dois = "wide" in nome, nome.endswith("2p")
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    xm2.entrar(md, dois=dois)
    erros = []
    for de, meio, prox, texto in PASSAGENS:
        erros += passagem(md, de, meio, prox, texto, dois)
    print(f"{nome}: {len(PASSAGENS)} passagens, puladas {md.r16(PULADAS)}, gravações {md.r16(SV_GRAVOU)}, "
          f"começaram mudas {MUDOS}, gravou no passo {max(PASSO)} do laço (máx.)")
    assert not erros, f"{nome}: " + "; ".join(erros)
    print(f"{nome}: OK")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--modo":
        modo(sys.argv[2], sys.argv[3])
        return
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)

    def roda(m):
        return m, subprocess.run([sys.executable, __file__, "--modo", m, rom], capture_output=True, text=True,
                                 env=os.environ)
    falhou = False
    with ThreadPoolExecutor(6) as ex:
        for m, r in ex.map(roda, ["normal-1p", "normal-2p", "wide-1p", "wide-2p",
                                        "demos-normal", "demos-wide"]):
            print((r.stdout.strip() or "") + ("\n" + r.stderr.strip()[-1500:] if r.returncode else ""))
            falhou |= r.returncode != 0
    if falhou:
        print("FALHOU")
        sys.exit(1)
    print("OK sem tela de seleção vazia entre fases")


if __name__ == "__main__":
    main()
