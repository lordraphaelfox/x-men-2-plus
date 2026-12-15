"""Sorteio do X-Men da Sibéria (bugs da v0.1 e v0.2 no aparelho de teste; boot do passo 6).

v0.1: sempre o Gambit. O original sorteia com o contador V da VDP num instante fixo do boot: no emulador sai
sempre o mesmo X-Men para a mesma ROM, núcleo e CPU Speed.
v0.2: o mod ressorteava no primeiro botão, e o X-Men do boot aparecia e trocava na tela.
Passo 6: o jogo abre direto na Sibéria, como o original; a semente ganha um número guardado na SRAM, que
a cada boot é lido, misturado e gravado de volta (save.asm, SementeSram).

Confere, nos núcleos normal e Wide, BOOTS boots seguidos, cada um num processo, levando a SRAM do anterior
(como desligar e ligar o console):
- o boot cai direto na Sibéria (cena 0), sem passar pelo logo/título;
- desde o primeiro quadro em que o objeto do P1 existe, a classe e $FFC644 são as do X-Men sorteado e não
  mudam por 300 quadros (com um botão no meio, que assume o controle);
- a semente da SRAM muda a cada boot; os X-Men variam (pelo menos 3 diferentes), todos de 0 a 5; o sorteio
  não conta como troca.
Rodar: python teste_sorteio.py [ROM]. Sai 0 se passou, 1 se falhou.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

BOOTS = 10
SR_SEMENTE = 4          # deslocamento da semente na SRAM ($300004)


def um_boot(rom, wide, sram_in, sram_out):
    """Um boot: devolve o X-Men pelo código de saída (10 + X-Men) ou 1 com a mensagem."""
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    dados = Path(sram_in).read_bytes()
    if dados:
        md.load_sram(dados)
    erros = []
    for _ in range(600):
        md.run(1)
        if md.r16(xm2.CENA) not in (0,):
            erros.append(f"o boot foi à cena {md.r16(xm2.CENA)} (devia abrir na Sibéria)")
            break
        if md.r32(xm2.P1):
            break
    else:
        erros.append("o P1 não nasceu em 600 quadros")
    cls, c = md.r32(xm2.P1), md.r8(xm2.P1_CHAR)
    if not erros and (c > 5 or cls != xm2.CLASSE_XMEN[c]):
        erros.append(f"no 1º quadro do P1: classe {cls:#x}, índice {c}")
    for i in range(300):
        if erros:
            break
        md.run(1, *(("B",) if 120 <= i < 123 else ()))
        if md.r32(xm2.P1) != cls or md.r8(xm2.P1_CHAR) != c:
            erros.append(f"mudou {i + 1} quadros depois de nascer: {c} -> {md.r8(xm2.P1_CHAR)}")
    if md.r16(0xFFFEA8):
        erros.append("o sorteio contou como troca")
    Path(sram_out).write_bytes(md.sram())
    if erros:
        print("; ".join(erros))
        sys.exit(1)
    sys.exit(10 + c)


def medir(rom, wide):
    nome = "Wide" if wide else "normal"
    saiu, sementes, erros = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        sram = Path(tmp) / "sram.bin"
        sram.write_bytes(b"")
        for b in range(BOOTS):
            r = subprocess.run([sys.executable, __file__, rom, "boot", "wide" if wide else "normal",
                                str(sram), str(sram)], env=dict(os.environ), capture_output=True, text=True)
            if r.returncode < 10:
                erros.append(f"boot {b + 1}: {r.stdout.strip() or r.stderr.strip()[-300:]}")
                break
            saiu.append(r.returncode - 10)
            d = sram.read_bytes()
            sementes.append(d[SR_SEMENTE:SR_SEMENTE + 4].hex() if len(d) >= 8 else "-")
    print(f"{nome}: {[xm2.NOME_XMEN[c] for c in saiu]}")
    assert not erros, f"{nome}: " + "; ".join(erros)
    assert len(set(sementes)) == len(sementes), f"{nome}: a semente da SRAM repetiu {sementes}"
    assert len(set(saiu)) >= 3, f"{nome}: só {len(set(saiu))} X-Men diferentes em {BOOTS} boots"


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if len(sys.argv) > 2 and sys.argv[2] == "boot":
        um_boot(rom, sys.argv[3] == "wide", sys.argv[4], sys.argv[5])
        return
    if len(sys.argv) > 2:
        try:
            medir(rom, sys.argv[2] == "wide")
        except (AssertionError, TimeoutError) as e:
            print(f"FALHOU: {e}")
            sys.exit(1)
        print("OK")
        return
    ruins = sum(subprocess.run([sys.executable, __file__, rom, m], env=dict(os.environ)).returncode != 0
                for m in ("normal", "wide"))
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()
