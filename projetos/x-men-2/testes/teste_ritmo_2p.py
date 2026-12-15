"""2P a 60 passadas/s com o mesmo ritmo de jogo do 1P (passo 1 do roteiro).

A 400% (sem lentidão), Cyclops escolhido na seleção, na fase seguinte:
- 1P: laço a 60/s, quadro de jogo (FFCC5E) a 60/s, tempo até o medidor de carga encher.
- 2P (o P2 entra com START): o mesmo laço a 60/s (o original faz 30), passo duplo 0, quadro de jogo
  a 60/s e o medidor enche no mesmo tempo (em VBlanks) que no 1P.
Com PASSADAS_2P = 30 no main.asm o teste espera o original (30/s, passo 1).
Uso: python teste_ritmo_2p.py ROM   (sai 0/1)
"""
import re
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402
import teste_fases  # noqa: E402

CYCLOPS = 1


def passadas_2p_config():
    asm = (AQUI.parent / "patch" / "main.asm").read_text(encoding="utf-8")
    m = re.search(r"^PASSADAS_2P\s+equ\s+(\d+)", asm, re.M)
    return int(m.group(1)) if m else 30


def ate_cyclops(md):
    """Sibéria -> Cerebro -> seleção: anda o cursor até o Cyclops e confirma."""
    xm2.entrar(md)
    md.run(60)
    if xm2.troca_ligada(md):                # passo 5: sem seleção; troca pela fileira e passa de fase
        xm2.escolher(md, CYCLOPS)
        md.w16(xm2.CENA_FIM, 1)
        xm2.passar_ate(md, 2)
        md.run(60)
        assert md.r8(xm2.P1_CHAR) == CYCLOPS, f"X-Men {md.r8(xm2.P1_CHAR)}, esperado Cyclops"
        return
    md.w16(xm2.CENA_FIM, 1)
    md.run_until(lambda m: m.r16(xm2.CENA) == 1, 600)
    md.w16(teste_fases.SEL_N, 0)
    for _ in range(400):
        md.press("START", 2, 20)
        if md.r16(teste_fases.SEL_N) in (6, 7) and md.r32(teste_fases.SEL_CURSOR) >> 16 == 0xFF:
            break
    md.run(120)
    cur = md.r32(teste_fases.SEL_CURSOR)
    for _ in range(8):
        if md.r8(cur + 0x3C) == CYCLOPS:
            break
        md.press("RIGHT", 2, 100)
    for _ in range(40):
        if md.r16(xm2.CENA) in xm2.FASES:
            break
        md.press("START", 2, 20)
    xm2.esperar_fase(md, None, 900)
    md.run(60)
    assert md.r8(xm2.P1_CHAR) == CYCLOPS, f"X-Men {md.r8(xm2.P1_CHAR)}, esperado Cyclops"


def medir(md, segundos=4):
    v0, g0, l0 = md.r32(xm2.VBLANK), md.r32(xm2.QUADRO_JOGO), md.r16(xm2.QUADRO_FASE)
    md.run(60 * segundos)
    s = (md.r32(xm2.VBLANK) - v0) / 60
    return (md.r32(xm2.QUADRO_JOGO) - g0) / s, (md.r16(xm2.QUADRO_FASE) - l0) / s


def carga(md, obj=xm2.P1, botao="A"):
    """VBlanks segurando A até o medidor (+$9E) chegar a $20 (solta antes e depois)."""
    md.run(30)
    v0 = md.r32(xm2.VBLANK)
    for _ in range(300):
        md.run(1, botao)
        if md.r16(obj + 0x9E) >= 0x20:
            break
    t = md.r32(xm2.VBLANK) - v0
    md.run(30)
    return t


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    alvo = passadas_2p_config()
    md = xm2.abrir(rom, opcoes={"genesis_plus_gx_overclock": "400",
                                "genesis_plus_gx_wide_overclock": "400"})
    ate_cyclops(md)
    md.run(150)   # o overclock só pega depois de ~100 quadros
    j1, l1 = medir(md)
    c1 = carga(md)
    # 2P: o original só deixa o P2 entrar no meio da fase durante a Sibéria (g_SiberiaIntro);
    # lá o sorteio dá Beast ao P1 e Cyclops ao P2. Mede o medidor de quem tiver (Cyclops/Gambit).
    md.reset()
    xm2.entrar(md, dois=True)
    if xm2.troca_ligada(md) and md.r8(xm2.P1_CHAR) not in (1, 2) and md.r8(xm2.P2_CHAR) not in (1, 2):
        md.run(200)
        xm2.escolher(md, CYCLOPS)
    md.run(150)
    j2, l2 = medir(md)
    passo = md.r8(xm2.PASSO2)
    quem = [(o, b) for o, c, b in ((xm2.P1, xm2.P1_CHAR, "A"), (xm2.P2, xm2.P2_CHAR, "2:A"))
            if md.r8(c) in (1, 2)]
    assert quem, f"nenhum jogador com medidor (X-Men {md.r8(xm2.P1_CHAR)}, {md.r8(xm2.P2_CHAR)})"
    c2 = carga(md, *quem[0])
    print(f"1P: laço {l1:.1f}/s, jogo {j1:.1f}/s, carga {c1} VBlanks")
    print(f"2P: laço {l2:.1f}/s, jogo {j2:.1f}/s, carga {c2} VBlanks, passo duplo {passo} (config {alvo}/s)")
    erros = []
    if not (59 <= l1 <= 61 and 59 <= j1 <= 61):
        erros.append("1P fora de 60/s")
    if not (alvo - 1 <= l2 <= alvo + 1):
        erros.append(f"2P laço {l2:.1f}/s, esperado {alvo}")
    if passo != (0 if alvo == 60 else 1):
        erros.append(f"passo duplo {passo}")
    if not 59 <= j2 <= 61:
        erros.append(f"2P ritmo de jogo {j2:.1f}/s (esperado 60, igual ao 1P)")
    if c1 >= 300 or abs(c2 - c1) > 2:
        erros.append(f"carga 1P {c1} x 2P {c2} VBlanks")
    if erros:
        print("FALHOU: " + "; ".join(erros))
        sys.exit(1)
    print("OK ritmo 2P")


if __name__ == "__main__":
    main()
