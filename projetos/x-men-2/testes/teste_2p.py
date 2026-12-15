"""2P na Sibéria: START no controle 2 entra no meio da fase, com outro X-Men; os dois andam;
no original a lógica cai para 30 passos por segundo (passo duplo, PASSO2 = 1) e volta a 60 quando um sai;
com PASSADAS_2P = 60 (main.asm) o laço vai a 60 quando a CPU dá (a 400% sempre) e volta ao passo duplo
quando a passada estoura o quadro (a 100% na Sibéria 2P). Nos dois o ritmo de JOGO fica em 60/s.
Rodar: python teste_2p.py [ROM]. Sai 0 se passou, 1 se falhou.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402


def ritmo(md, quadros=120, *bt):
    a, v, j = md.r16(xm2.QUADRO_FASE), md.r32(xm2.VBLANK), md.r32(xm2.QUADRO_JOGO)
    md.run(quadros, *bt)
    ritmo.jogo = md.r32(xm2.QUADRO_JOGO) - j
    return md.r16(xm2.QUADRO_FASE) - a, md.r32(xm2.VBLANK) - v


def main():
    md = xm2.abrir()
    xm2.entrar(md, dois=True)
    c1, c2 = md.r8(xm2.P1_CHAR), md.r8(xm2.P2_CHAR)
    assert c2 <= 5 and c1 != c2, f"personagens P1 {c1} P2 {c2}"
    assert xm2.vida(md, xm2.P2) >= 0x600, f"vida P2 {xm2.vida(md, xm2.P2):#x}"
    troca = md.r16(0xFFFE80) == 0x5850     # troca dinâmica (passo 5): sem vidas
    assert troca or md.r16(xm2.P2_VIDAS) == 8, f"vidas P2 {md.r16(xm2.P2_VIDAS)}"
    p1, p2 = xm2.pos(md), xm2.pos(md, xm2.P2)
    da, dv = ritmo(md, 120, "RIGHT", "2:RIGHT")
    q1, q2 = xm2.pos(md), xm2.pos(md, xm2.P2)
    assert q1[0] > p1[0] + 30 and q2[0] > p2[0] + 30, f"não andaram: P1 {p1}->{q1} P2 {p2}->{q2}"
    from teste_ritmo_2p import passadas_2p_config
    jogo = ritmo.jogo
    assert abs(jogo - dv) <= 4, f"ritmo de jogo {jogo} quadros em {dv} VBlanks (devia acompanhar)"
    rapido = (os.environ.get("MD_OC") or "100").rstrip("%") not in ("", "100")
    if passadas_2p_config() == 60:
        if rapido:
            assert md.r8(xm2.PASSO2) == 0 and da >= dv - 4, f"2P com overclock devia ir a 60: {da}/{dv}"
        else:
            assert da >= dv // 2 - 4, f"2P abaixo do original: {da}/{dv}"
    else:
        assert md.r8(xm2.PASSO2) == 1 and abs(da * 2 - dv) <= 4, f"2P devia ser meio ritmo: {da}/{dv}"
    # P2 sai (morre no original; REMOVE 2P na pausa do mod, onde quem morre escolhe outro X-Men):
    # o jogo volta ao passo simples
    if troca:
        md.run(2, "START")
        md.run(8)
        md.run(2, "DOWN")
        md.run(4)
        md.run(2, "START")
        md.run(20)
    if not troca:
        md.w16(xm2.P2 + xm2.O_VIDA, 1)
    for _ in range(0 if troca else 40):
        md.run(10, "2:LEFT")
        md.w16(xm2.P2 + xm2.O_VIDA, 0)
        if md.r8(xm2.VIVOS) == 1:
            break
    md.run(60)
    da1, dv1 = ritmo(md, 120)
    print(f"OK P1 {c1} P2 {c2}; 2P {da}/{dv} (jogo {jogo}); depois de o P2 cair: vivos {md.r8(xm2.VIVOS)}, ritmo {da1}/{dv1}")
    assert md.r8(xm2.VIVOS) == 1 and md.r8(xm2.PASSO2) == 0 and da1 >= dv1 - 4, "não voltou a 1P"


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
