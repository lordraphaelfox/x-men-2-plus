"""Glitch de overclock (passo 1): com a mesma entrada, 300/400/500% de CPU dão a mesma lógica e a
mesma tela, passada a passada, nos dois núcleos (Genesis Plus GX e o Wide, sem as faixas laterais).

Sem a correção da corrida do VBlank (main.asm, NovoWaitVBlank) a 400% metade das telas da
Sibéria sai com a tabela de sprites cortada e a 500% quase todas. A 100-200% o jogo pode ficar lento,
e quadro lento muda a lógica (algo preso ao VBlank roda de novo): por isso compara de 300% para cima.
Casos: Sibéria 1P e 2P, CloneA1 2P (a fase mais pesada). Usa caca_overclock.py (estado a 100%,
entrada pelo número da passada).
Uso: python teste_overclock_tela.py ROM   (sai 0/1)
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402
import caca_overclock as caca  # noqa: E402

CASOS = [(0, False), (0, True), (39, True)]
OCS = (300, 400, 500)
PASSADAS = 500
DESDE = 150   # o overclock só pega ~100 quadros depois do load_state


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    me = str(AQUI / "caca_overclock.py")
    pasta = Path(tempfile.mkdtemp(prefix="xm2_oc_"))

    def roda(args):
        r = subprocess.run([sys.executable, me] + [str(a) for a in args], capture_output=True, text=True, timeout=900)
        if r.returncode:
            raise RuntimeError(r.stdout[-300:] + r.stderr[-600:])

    casos = [(n, c, d) for n in ("gx", "wide") for c, d in CASOS]
    nome = {k: f"{k[0]}_{k[1]:02}_{'2p' if k[2] else '1p'}" for k in casos}
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda k: roda(["estado", rom, k[0], k[1], int(k[2]), pasta / f"{nome[k]}.state"]), casos))
        list(ex.map(lambda t: roda(["rodar", rom, t[0][0], t[1], pasta / f"{nome[t[0]]}.state", PASSADAS,
                                    pasta / f"{nome[t[0]]}_{t[1]}.jsonl"]), [(k, oc) for k in casos for oc in OCS]))
    falhas = []
    for k in casos:
        base, _ = caca.ler(pasta / f"{nome[k]}_400.jsonl")
        for oc in (300, 500):
            o, fim = caca.ler(pasta / f"{nome[k]}_{oc}.jsonl")
            dif = {ch: [p for p in base if p >= DESDE and p in o and base[p][ch] != o[p][ch]] for ch in ("r", "c")}
            ruins = {ch: len(v) for ch, v in dif.items() if v}
            print(f"{nome[k]} ({xm2.FASES[k[1]]}) {oc}% x 400%: {len(o)} passadas"
                  + (f", diferem {ruins} (primeira {min(min(v) for v in dif.values() if v)})" if ruins else ", iguais"))
            if len(o) < PASSADAS * 0.9 or (fim and fim["parado"] > 600):
                falhas.append(f"{nome[k]} {oc}%: parou em {len(o)} passadas")
            if ruins:
                falhas.append(f"{nome[k]} {oc}%: {ruins}")
    if falhas:
        print("FALHOU:\n  " + "\n  ".join(falhas))
        sys.exit(1)
    print("OK tela e lógica iguais a 300/400/500%")


if __name__ == "__main__":
    main()
