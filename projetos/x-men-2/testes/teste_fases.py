"""Troca de fase pela RAM e telas entre fases.

1. Cada uma das 23 fases, saltando da Sibéria pela RAM (CENA = alvo - 1, CENA_FIM = 1): a fase
   começa, o X-Men está vivo e na tela, o laço anda e o jogador se mexe.
2. Fluxo natural: fim da Sibéria -> Cerebro -> seleção com 6 rostos -> escolhe outro X-Men ->
   SentinelsD1 com ele.
3. Magneto: a seleção depois de Avalon (cena 18) tem 7 rostos.
Rodar: python teste_fases.py [ROM]. Um processo por fase, em paralelo. Sai 0 se passou.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

SEL_N = 0xFFC6F2      # g_SceneVar3B0E na seleção: quantos rostos
SEL_CURSOR = 0xFFC6D8  # ponteiro do cursor do P1 na seleção (+$3C = personagem)


def uma_fase(cena):
    md = xm2.abrir()
    xm2.entrar(md)
    xm2.ir_para_cena(md, cena)
    md.run(120)
    # AvalonB1 abre com a câmera passeando pela fase: espera o X-Men aparecer (até 15 s)
    def na_tela(m):
        x, y = xm2.pos(m)
        return -32 <= x - m.r16(xm2.CAM_X) <= 352 and -64 <= y - m.r16(xm2.CAM_Y) <= 288
    md.run_until(na_tela, 900)
    assert md.r16(xm2.CENA) == cena, f"cena {md.r16(xm2.CENA)}"
    assert 0 < xm2.vida(md) <= 0x900, f"vida {xm2.vida(md):#x}"
    x, y = xm2.pos(md)
    cx, cy = md.r16(xm2.CAM_X), md.r16(xm2.CAM_Y)
    assert -32 <= x - cx <= 352 and -64 <= y - cy <= 288, f"X-Men fora da tela: {x},{y} câmera {cx},{cy}"
    laco = xm2.Laço(md)
    maior = 0
    for i in range(300):
        md.run(1, "LEFT" if (i // 60) % 2 else "RIGHT")
        maior = max(maior, laco.ok())
    x2, y2 = xm2.pos(md)
    assert maior < 60, f"laço parado {maior} quadros"
    return f"{cena:2} {xm2.FASES[cena]:12} x,y {x},{y} -> {x2},{y2} câmera {cx},{cy}"


def selecao(md):
    """Da tela Cerebro até a fase seguinte, escolhendo 2 rostos à direita. Devolve (rostos, escolhido)."""
    n = esc = None
    md.w16(SEL_N, 0)   # valor velho da seleção anterior
    for _ in range(400):
        md.press("START", 2, 20)
        if md.r16(SEL_N) in (6, 7) and md.r32(SEL_CURSOR) >> 16 == 0xFF:
            break
    md.run(120)   # o cursor ignora o controle enquanto a animação do rosto roda
    n = md.r16(SEL_N)
    cur = md.r32(SEL_CURSOR)
    c0 = md.r8(cur + 0x3C)
    for _ in range(2):
        md.press("RIGHT", 2, 100)
    esc = md.r8(cur + 0x3C)
    for _ in range(40):            # START confirma; já na fase, START pausaria: para de apertar
        if md.r16(xm2.CENA) in xm2.FASES:
            break
        md.press("START", 2, 20)
    xm2.esperar_fase(md, None, 900)
    return n, c0, esc


def fluxo():
    md = xm2.abrir()
    xm2.entrar(md)
    md.run(60)
    md.w16(xm2.CENA_FIM, 1)
    if xm2.troca_ligada(md):                # passo 5: sem seleção, segue com o mesmo X-Men
        c = md.r8(xm2.P1_CHAR)
        xm2.passar_ate(md, 2)
        assert md.r8(xm2.P1_CHAR) == c, f"X-Men mudou na passagem: {c} -> {md.r8(xm2.P1_CHAR)}"
        return f"fluxo: sem seleção (troca dinâmica), cena 2 com o mesmo X-Men {c}; Magneto: teste_troca"
    md.run_until(lambda m: m.r16(xm2.CENA) == 1, 600)
    n, c0, esc = selecao(md)
    assert n == 6, f"seleção com {n} rostos (esperado 6 antes de Avalon)"
    assert esc != c0, f"cursor não andou ({c0})"
    assert md.r16(xm2.CENA) == 2 and md.r8(xm2.P1_CHAR) == esc, \
        f"cena {md.r16(xm2.CENA)} X-Men {md.r8(xm2.P1_CHAR)} (escolhido {esc})"
    # Magneto: fim de AvalonA4 -> Cerebro BaniMaza (18) -> seleção com 7
    md.w16(xm2.CENA, 17)
    md.w8(xm2.CENA_FIXADA, 0)
    md.w16(xm2.CENA_FIM, 1)
    md.run_until(lambda m: m.r16(xm2.CENA) == 18, 900)
    n2, _, esc2 = selecao(md)
    assert n2 == 7, f"seleção depois de Avalon com {n2} rostos (esperado 7, Magneto)"
    return f"fluxo: seleção 6 rostos, escolheu {esc}; depois de Avalon {n2} rostos, cena {md.r16(xm2.CENA)}"


def main():
    if len(sys.argv) > 2 and sys.argv[2] == "--uma":
        print(uma_fase(int(sys.argv[3])) if sys.argv[3] != "fluxo" else fluxo())
        return
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_ORIGINAL)
    alvos = [str(c) for c in xm2.FASES if c] + ["fluxo"]

    def roda(a):
        r = subprocess.run([sys.executable, __file__, rom, "--uma", a], capture_output=True, text=True, timeout=600)
        return a, r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:]

    falhas = 0
    with ThreadPoolExecutor(8) as ex:
        for a, rc, out in ex.map(roda, alvos):
            print(("ok   " if rc == 0 else "FALHA") + " " + (out[0] if out else a))
            falhas += rc != 0
    if falhas:
        print(f"FALHOU: {falhas} de {len(alvos)}")
        sys.exit(1)
    print(f"OK {len(alvos)} casos")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
