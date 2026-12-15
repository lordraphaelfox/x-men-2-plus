"""Boot até a Sibéria em 1P (direto, como o original): X-Men sorteado, vida cheia, anda, ataca, controle 2 parado não entra.
Rodar: python teste_1p.py [ROM]. Sai 0 se passou, 1 se falhou.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402


def main():
    md = xm2.abrir()
    f = xm2.entrar(md)
    limite = 1500 if xm2.troca_ligada(md) else 600     # folga (no passo 5 o mod passava pelo título)
    assert f < limite, f"demorou para cair na Sibéria (quadro {f})"
    c = md.r8(xm2.P1_CHAR)
    assert 0 <= c <= 5, f"X-Men sorteado fora de 0-5: {c}"
    assert md.r8(xm2.P2_CHAR) == 0xFF and md.r8(xm2.VIVOS) == 1, "2P entrou sem apertar START"
    assert xm2.vida(md) in (0x700, 0x600), f"vida inicial {xm2.vida(md):#x}"
    if md.r16(0xFFFE80) == 0x5850:          # troca dinâmica (passo 5): sem vidas, pool de 7 X-Men
        assert md.r16(0xFFFE82 + 2 * c) == xm2.vida(md), "vida do X-Men fora do pool"
    else:
        assert md.r16(xm2.P1_VIDAS) == 8, f"vidas {md.r16(xm2.P1_VIDAS)} (9 menos a que está em jogo)"
    x0, _ = xm2.pos(md)
    md.run(120, "RIGHT")
    x1, _ = xm2.pos(md)
    assert x1 > x0 + 60, f"não andou: {x0} -> {x1}"
    assert md.r16(xm2.CAM_X) > 0, "câmera não acompanhou"
    # ritmo: 1P a 60 passos de lógica por segundo
    a, v = md.r16(xm2.QUADRO_FASE), md.r32(xm2.VBLANK)
    md.run(120, "RIGHT")
    da, dv = md.r16(xm2.QUADRO_FASE) - a, md.r32(xm2.VBLANK) - v
    assert da >= dv - 4 and md.r8(xm2.PASSO2) == 0, f"ritmo 1P {da}/{dv}, passo2 {md.r8(xm2.PASSO2)}"
    print(f"OK X-Men {c}, x {x0}->{x1}, ritmo {da}/{dv} (quadro {md.frame})")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
