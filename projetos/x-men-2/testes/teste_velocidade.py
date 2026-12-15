"""Critério de velocidade (CLAUDE.md): sem crash a 100/400/500% de CPU, em 1P e 2P, nas 23 fases,
mais o ciclo sem controle (Sibéria de abertura, logos, título e demonstrações).

Crash = o laço da fase parado mais de 300 quadros (pausa e carregamento não acontecem no roteiro:
START não é apertado e a fase não acaba), ou erro no processo.
Lentidão (CLAUDE.md): a 400% e acima, 1P e 2P sem lentidão = no máximo 3 s seguidos abaixo de
50 passadas/s (2P: abaixo de 25 se PASSADAS_2P = 30 no main.asm, o ritmo do original). A 100% só
relatada (lento permitido).
Uso: python teste_velocidade.py [ROM] [--quadros 1800] [--wide]. Com MD_OC=400 roda só esse valor, no núcleo
normal e no Wide; com --wide (ou MD_WIDE=1) só no Genesis Plus GX Wide (400 px).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402


def passadas_2p():
    import re
    asm = (AQUI.parent / "patch" / "main.asm").read_text(encoding="utf-8")
    m = re.search(r"^PASSADAS_2P\s+equ\s+(\d+)", asm, re.M)
    return int(m.group(1)) if m else 30


def ciclo_sem_controle(rom, oc, wide=False):
    """Do boot, sem tocar no controle, 6000 quadros: Sibéria sozinha, logos, título, demos."""
    if wide:
        md = xm2.abrir_wide(rom, opcoes={"genesis_plus_gx_wide_overclock": str(oc)})
    else:
        md = xm2.abrir(rom, opcoes={"genesis_plus_gx_overclock": str(oc)})
    cenas, v0, ult, parado, maior = [], 0, -1, 0, 0
    for i in range(6000):
        md.run(1)
        c = md.r16(xm2.CENA)
        if not cenas or cenas[-1] != c:
            cenas.append(c)
        v = md.r32(xm2.VBLANK)
        parado = parado + 1 if v == ult else 0
        maior, ult = max(maior, parado), v
    return cenas, maior


def main():
    if "--ciclo" in sys.argv:
        i = sys.argv.index("--ciclo")
        print(json.dumps(ciclo_sem_controle(sys.argv[i + 1], int(sys.argv[i + 2]), "--wide" in sys.argv)))
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = args[0] if args else str(xm2.ROM_ORIGINAL)
    quadros = sys.argv[sys.argv.index("--quadros") + 1] if "--quadros" in sys.argv else "1800"
    ocs = [int(os.environ["MD_OC"].rstrip("%"))] if os.environ.get("MD_OC") else [100, 400, 500]
    if "--wide" in sys.argv or os.environ.get("MD_WIDE") == "1":
        nucleos = [True]
    elif os.environ.get("MD_OC"):
        nucleos = [False, True]      # bateria com MD_OC: critério nos dois núcleos (o Wide é o do passo 4)
    else:
        nucleos = [False]
    falhas = []
    for wide, oc in [(w, o) for w in nucleos for o in ocs]:
        nuc = "Wide " if wide else ""
        for dois in (False, True):
            cmd = [sys.executable, str(AQUI / "medir_fases.py"), rom, "--oc", str(oc), "--quadros", quadros]
            if dois:
                cmd.append("--dois")
            if wide:
                cmd.append("--wide")
            env = dict(os.environ)
            env.pop("MD_OC", None)   # a opção vai explícita
            out = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=1800).stdout
            res = [json.loads(l) for l in out.splitlines() if l.startswith("{")]
            lentas = []
            meia = dois and passadas_2p() == 30
            for r in res:
                if "erro" in r or r["maior_parada"] > 300 or r["cenas"] != [r["cena"]]:
                    falhas.append(f"{nuc}{oc}% {'2P' if dois else '1P'} cena {r['cena']}: {r}")
                    continue
                if r["ritmo_min"] < (29 if meia else 55):
                    lentas.append(f"{r['nome']} min {r['ritmo_min']} méd {r['ritmo_med']}")
                seg = r["seg25"] if meia else r["seg50"]
                if oc >= 400 and seg > 3:
                    falhas.append(f"{nuc}{oc}% {'2P' if dois else '1P'} {r['nome']}: lento {seg} s seguidos "
                                  f"(min {r['ritmo_min']}, méd {r['ritmo_med']})")
            med = sum(r.get("ritmo_med", 0) for r in res) / max(1, len(res))
            print(f"{nuc}{oc}% {'2P' if dois else '1P'}: {len(res)} fases, ritmo médio {med:.1f}/s"
                  + (f"; abaixo do normal: {', '.join(lentas)}" if lentas else ""))
            if len(res) != len(xm2.FASES):
                falhas.append(f"{nuc}{oc}% {'2P' if dois else '1P'}: só {len(res)} fases mediram")
        env = dict(os.environ)
        env.pop("MD_OC", None)
        r = subprocess.run([sys.executable, __file__, "--ciclo", rom, str(oc)] + (["--wide"] if wide else []), capture_output=True, text=True, env=env)
        cenas, maior = json.loads(r.stdout.strip().splitlines()[-1])
        print(f"{nuc}{oc}% sem controle: cenas {cenas}, VBlank parado no máx. {maior} quadros")
        if maior > 300 or 48 not in cenas:
            falhas.append(f"{nuc}{oc}% ciclo sem controle: cenas {cenas}, parado {maior}")
    if falhas:
        print("FALHOU:\n  " + "\n  ".join(falhas))
        sys.exit(1)
    print("OK sem crash em " + "/".join(f"{o}%" for o in ocs))


if __name__ == "__main__":
    main()
