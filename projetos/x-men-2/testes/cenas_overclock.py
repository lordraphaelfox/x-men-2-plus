"""Cenas fora da fase com overclock: alguma acelera (espera por laço de CPU em vez de VBlank)?

Mede em quantos quadros cada cena dura, sem controle (Sibéria de abertura, logos, título, demos) e
num caminho com seleção (Sibéria -> Cerebro -> seleção -> fase), em 100/400/500% e nos dois núcleos.
Uma cena presa ao VBlank dura o mesmo número de quadros em qualquer CPU Speed.
Uso: python cenas_overclock.py ROM            (sai 0/1; roda cada caso num processo)
     python cenas_overclock.py --um ROM NUCLEO OC MODO
"""
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402
import caca_overclock as caca  # noqa: E402


def linha_do_tempo(md, quadros, botoes=lambda i: ()):
    cenas, ult = [], None
    for i in range(quadros):
        md.run(1, *botoes(i))
        c = (md.r16(xm2.CENA), md.r8(0xFFC942))   # cena, dentro do laço da fase
        if c != ult:
            cenas.append([c[0], c[1], md.frame])   # quadros do emulador (o contador de VBlank zera no boot do jogo)
            ult = c
    return cenas


def um(rom, nucleo, oc, modo):
    md = caca.abrir(rom, nucleo, oc)
    if modo == "sem_controle":
        return linha_do_tempo(md, 7000)
    # com seleção: entra, acaba a Sibéria, aperta START na Cerebro/seleção como o teste_fases
    xm2.entrar(md)
    md.run(200)
    md.w16(xm2.CENA_FIM, 1)
    t = linha_do_tempo(md, 3000, lambda i: ("START",) if i % 22 < 2 and md.r16(xm2.CENA) not in xm2.FASES else ())
    return t


def main():
    if sys.argv[1] == "--um":
        print(json.dumps(um(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])))
        return
    rom = sys.argv[1]
    falhas = []
    for nucleo in ("gx", "wide"):
        for modo in ("sem_controle", "selecao"):
            res = {}
            for oc in (100, 400, 500):
                r = subprocess.run([sys.executable, __file__, "--um", rom, nucleo, str(oc), modo],
                                   capture_output=True, text=True, timeout=900)
                res[oc] = json.loads(r.stdout.strip().splitlines()[-1])
            # duração (em quadros) de cada cena, na ordem
            dur = {oc: [(a[0], b[2] - a[2]) for a, b in zip(t, t[1:])] for oc, t in res.items()}
            print(f"{nucleo} {modo}:")
            for oc in (100, 400, 500):
                print(f"  {oc}%: " + " ".join(f"{c}:{d}" for c, d in dur[oc]))
            for oc in (400, 500):
                for (c1, d1), (c2, d2) in zip(dur[100], dur[oc]):
                    if c1 != c2:
                        break   # a sequência muda (sorteio pela HV da VDP na Sibéria): para aqui
                    if c1 not in xm2.FASES and d2 < d1 * 0.9 - 5:
                        falhas.append(f"{nucleo} {modo} {oc}%: cena {c1} {d1} -> {d2} quadros")
    if falhas:
        print("ACELERA:\n  " + "\n  ".join(falhas))
        sys.exit(1)
    print("OK: nenhuma cena fora da fase fica mais curta com overclock")


if __name__ == "__main__":
    main()
