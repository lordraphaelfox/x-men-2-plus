"""Save do passo 6 (save.asm): um slot na SRAM, gravado no começo de cada fase depois da Sibéria;
na Sibéria, a pausa de 1P mostra CONTINUE quando há save (A/B/C continua, START sai da pausa).

Cada etapa é um processo (o núcleo só carrega a SRAM antes do 1º quadro), levando a SRAM da anterior:
1. SRAM vazia: a pausa da Sibéria é a do jogo (sem CONTINUE). 2P entra; vai à BaniMazaB2 (cena 19):
   o save tem cena 19, o X-Men de cada jogador e Magneto liberado.
2. Liga de novo: Sibéria com outro sorteio; pausa abre o CONTINUE; START fecha e o jogo anda; pausa e A
   carregam a cena 19 com os dois X-Men gravados (2P em campo), tela ligada, sem mudar depois. Vai à
   BaniMazaA1 (21): o save passa a 21.
3. Liga de novo: CONTINUE carrega a 21 com os mesmos X-Men.
4. Liga de novo e joga a Sibéria até o fim sem continuar: jogo novo, a SentinelsD1 (2) grava por cima, 1P.
Casos: núcleo normal com controle de 6 e de 3 botões, e Wide. Rodar: python teste_save.py [ROM].
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

SV_ABERTO, SV_CARREGOU, SV_GRAVOU = 0xFFFEB6, 0xFFFEB7, 0xFFFEB8
VDPREG1 = 0xFFE4B8
REG = 0x10      # registro na SRAM: +0 mágico $5853, +2 cena, +4 P1, +5 P2, +6 Magneto, +8 soma


def registro(md):
    d = md.sram()
    if len(d) < REG + 10:
        return None
    r = d[REG:REG + 10]
    return {"mag": r[0] << 8 | r[1], "cena": r[2] << 8 | r[3], "p1": r[4], "p2": r[5], "magneto": r[6]}


def pausa(md):
    """Aperta START (toque) e espera o modal ou a pausa do jogo. Devolve True se o CONTINUE abriu."""
    md.run_until(lambda m: m.r8(0xFFC7FE) == 0 and m.r16(xm2.CENA_FIM) == 0, 600)   # fim do fade
    md.run(5)
    md.press("START", 3, 2)
    for _ in range(30):
        if md.r8(SV_ABERTO):
            return True
        md.run(1)
    return False


def sai_pausa_jogo(md):
    """Pausa do jogo (sem save): START de novo até o laço andar."""
    for _ in range(10):
        md.press("START", 3, 20)
        q = md.r16(xm2.QUADRO_FASE)
        md.run(10)
        if md.r16(xm2.QUADRO_FASE) != q:
            return
    raise AssertionError("a pausa do jogo não saiu")


def continuar(md, cena):
    assert pausa(md), "a pausa da Sibéria não abriu o CONTINUE com save"
    md.press("A", 3)
    xm2.esperar_fase(md, cena)
    assert md.r8(SV_CARREGOU) == 1, "SV_CARREGOU não ligou"
    assert md.r16(VDPREG1) & 0x40, f"tela desligada depois de carregar (reg1 {md.r16(VDPREG1):#x})"


def confere_xmen(md, p1, p2):
    for p, end, c in ((xm2.P1, xm2.P1_CHAR, p1), (xm2.P2, xm2.P2_CHAR, p2)):
        assert md.r8(end) == c, f"X-Men {end:#x}: {md.r8(end)} (gravado {c})"
        if c != 0xFF:
            assert md.r32(p) == xm2.CLASSE_XMEN[c], f"classe do objeto {md.r32(p):#x} (X-Men {c})"
    if p2 != 0xFF:
        assert md.r8(xm2.VIVOS) == 2, f"2P não está em campo (vivos {md.r8(xm2.VIVOS)})"
    for _ in range(300):
        md.run(1)
        assert md.r8(xm2.P1_CHAR) == p1 and md.r8(xm2.P2_CHAR) == p2, "o X-Men mudou depois de carregar"


def etapa(n, rom, wide, sram_in, sram_out):
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    dados = Path(sram_in).read_bytes()
    if dados:
        md.load_sram(dados)
    xm2.entrar(md)
    assert md.r16(xm2.CENA) == 0, "não abriu na Sibéria"
    ant = registro(md)
    if n == 1:
        assert not pausa(md), "CONTINUE abriu sem save"
        sai_pausa_jogo(md)
        md.run(30)
        md.press_until(lambda m: m.r8(xm2.P2_CHAR) != 0xFF and m.r8(xm2.VIVOS) == 2, "2:START", 600)
        md.run(30)
        p1, p2 = md.r8(xm2.P1_CHAR), md.r8(xm2.P2_CHAR)
        xm2.ir_para_cena(md, 19)
        r = registro(md)
        assert r and r["mag"] == 0x5853, f"não gravou: {r}"
        assert (r["cena"], r["p1"], r["p2"], r["magneto"]) == (19, p1, p2, 1), f"save {r}, RAM {p1} {p2}"
    elif n in (2, 3):
        alvo = 19 if n == 2 else 21
        assert ant and ant["cena"] == alvo, f"save de antes: {ant}"
        if n == 2:      # START sai da pausa sem carregar
            assert pausa(md), "a pausa da Sibéria não abriu o CONTINUE com save"
            md.press("START", 3, 5)
            assert not md.r8(SV_ABERTO), "START não fechou o CONTINUE"
            q = md.r16(xm2.QUADRO_FASE)
            md.run(30)
            assert md.r16(xm2.QUADRO_FASE) != q and md.r16(xm2.CENA) == 0, "o jogo não voltou à Sibéria"
            md.run(30)
        continuar(md, alvo)
        confere_xmen(md, ant["p1"], ant["p2"])
        if n == 2:
            xm2.ir_para_cena(md, 21)
            r = registro(md)
            assert (r["mag"], r["cena"], r["p1"], r["p2"]) == (0x5853, 21, ant["p1"], ant["p2"]), f"save {r}"
    else:
        p1 = md.r8(xm2.P1_CHAR)
        xm2.ir_para_cena(md, 2)
        r = registro(md)
        assert (r["mag"], r["cena"], r["p1"], r["p2"], r["magneto"]) == (0x5853, 2, p1, 0xFF, 0), \
            f"jogo novo não gravou por cima: {r}"
        assert not md.r8(SV_CARREGOU)
    Path(sram_out).write_bytes(md.sram())


def caso(rom, nome, pad):
    wide = nome == "wide"
    env = dict(os.environ, XM_PAD=pad)
    with tempfile.TemporaryDirectory() as tmp:
        sram = Path(tmp) / "sram.bin"
        sram.write_bytes(b"")
        for n in (1, 2, 3, 4):
            r = subprocess.run([sys.executable, __file__, rom, "etapa", str(n), nome, str(sram)],
                               env=env, capture_output=True, text=True)
            if r.returncode:
                print(f"{nome} {pad} botões, etapa {n}: FALHOU {r.stdout.strip()} {r.stderr.strip()[-600:]}")
                return False
    print(f"{nome} {pad} botões: OK")
    return True


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if len(sys.argv) > 2 and sys.argv[2] == "etapa":
        try:
            etapa(int(sys.argv[3]), rom, sys.argv[4] == "wide", sys.argv[5], sys.argv[5])
        except (AssertionError, TimeoutError) as e:
            print(e)
            sys.exit(1)
        return
    ok = all([caso(rom, "normal", "6"), caso(rom, "normal", "3"), caso(rom, "wide", "6")])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
