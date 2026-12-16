"""Espera do VBlank dormindo (NovoWaitVBlank, DORME no main.asm): mais barata para o emulador, com o jogo igual.

Monta a mesma fonte com -D DORME=0 (espera antiga, mesmos endereços) e compara com a ROM do teste:
- igualdade: mesma entrada ao acaso nas 23 fases, 1P e 2P, nos dois núcleos, a 400 e 500%: a RAM inteira (menos
  a pilha), a VRAM e a tela, a cada 10 quadros, têm de ser idênticas;
- ganho: tempo de emulação por quadro a 500%, blocos alternados das duas ROMs em processos seguidos; mediana.
  Exige GANHO_MIN de redução (o medido está no NOTAS.md; a folga é para PC ocupado).
A 100% a hora em que a V-int entra muda por algumas instruções e quadro lento muda a lógica: lá só confere que o
jogo anda e que o ritmo não é pior (PIOR_MAX passadas em 1000).
Se a ROM dada não é a desta fonte, falha. python teste_espera.py [ROM] [--rapido: 6 fases]; sai 0/1.
"""
import hashlib
import json
import random
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import robo  # noqa: E402
import xm2  # noqa: E402

GANHO_MIN = 0.15
PIOR_MAX = 10
QUADROS = 900
FASES_TEMPO = (0, 31, 39, 41)


def abre(rom, wide, oc):
    k = "genesis_plus_gx_wide_overclock" if wide else "genesis_plus_gx_overclock"
    return (xm2.abrir_wide if wide else xm2.abrir)(rom, opcoes={k: str(oc)})


def prepara(rom, wide, oc, cena, nj):
    md = abre(rom, wide, oc)
    md.run(130)                                      # o overclock só pega depois de ~100 quadros
    xm2.entrar(md, nj == 2)
    if cena:
        xm2.com_xmen(md, xm2.WOLVERINE, cena)
    md.run(120)
    return md


def entradas(semente, nj):
    r, ap, f = random.Random(semente), [], 0
    while True:
        if f % 12 == 0:
            ap = [p + b for p in ("", "2:")[:nj] for b, q in
                  (("LEFT", .3), ("RIGHT", .5), ("UP", .1), ("DOWN", .15), ("B", .4), ("A", .3), ("C", .3)) if r.random() < q]
        yield ap
        f += 1


def um_igual(rom, wide, oc, cena, nj):
    md = prepara(rom, wide, oc, cena, nj)
    ram, tela, l0, v0 = [], [], md.r16(xm2.QUADRO_FASE), md.r32(xm2.VBLANK)
    ent = entradas(cena * 2 + nj, nj)
    for f in range(QUADROS):
        if f % 20 == 0:
            robo.cura(md)
        md.run(1, *next(ent))
        if f % 10 == 9:
            r = md.ram()
            # fora: pilha (topo $FFC518; o descompactador Nemesis desce até ~$FFAF20 no carregamento e deixa lá
            # quadros de interrupção, que dependem do ponto em que a V-int pegou a espera)
            ram.append(hashlib.md5(r[:0xAE00] + r[0xC518:] + md.vram()).hexdigest()[:12])
            tela.append(md.screen_hash()[:12])
    return {"ram": ram, "tela": tela, "laco": (md.r16(xm2.QUADRO_FASE) - l0) & 0xFFFF, "vb": md.r32(xm2.VBLANK) - v0,
            "cena": md.r16(xm2.CENA)}


def um_tempo(rom, wide, cena):
    md = prepara(rom, wide, 500, cena, 1)
    md._video_cb = lambda *a: None
    ent, t = entradas(cena, 1), []
    for f in range(600):
        if f % 20 == 0:
            robo.cura(md)
        b = next(ent)
        a = time.perf_counter()
        md.run(1, *b)
        t.append(time.perf_counter() - a)
    return statistics.median(t) * 1000


def filho(*a):
    p = subprocess.run([sys.executable, __file__, "--um", *map(str, a)], capture_output=True, text=True, timeout=600)
    if p.returncode:
        raise RuntimeError(f"{a}: {p.stderr.strip()[-400:]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def monta(pasta, dorme):
    sai = pasta / f"dorme{dorme}.bin"
    p = subprocess.run([sys.executable, str(xm2.RAIZ / "ferramentas" / "mdpatch.py"), str(AQUI.parent), "-o", str(sai)]
                       + ([] if dorme else ["-D", "DORME=0"]), capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError("montagem: " + (p.stdout + p.stderr)[-400:])
    return sai


def main():
    a = sys.argv[1:]
    if a and a[0] == "--um":
        if a[1] == "igual":
            print(json.dumps(um_igual(a[2], a[3] == "True", int(a[4]), int(a[5]), int(a[6]))))
        else:
            print(json.dumps(um_tempo(a[2], a[3] == "True", int(a[4]))))
        return 0
    rapido = "--rapido" in a
    a = [x for x in a if not x.startswith("--")]
    rom = Path(a[0]) if a else xm2.ROM_MOD
    pasta = Path(tempfile.mkdtemp(prefix="xm2_espera_"))
    if monta(pasta, 1).read_bytes() != rom.read_bytes():
        print("FALHOU: a ROM do teste não é a montagem desta fonte; a comparação com DORME=0 não valeria")
        return 1
    antiga = monta(pasta, 0)
    dif = sum(x != y for x, y in zip(antiga.read_bytes(), rom.read_bytes()))
    falhas = [] if 0 < dif <= 4 else [f"DORME=0 muda {dif} bytes (esperado: 1 do desvio e até 2 do checksum)"]

    fases = [0, 13, 21, 31, 39, 41] if rapido else list(xm2.FASES)
    casos = [(w, oc, c, nj) for w in (False, True) for oc in (100, 400, 500) for nj in (1, 2) for c in fases]
    with ThreadPoolExecutor(10) as ex:
        novos = list(ex.map(lambda k: filho("igual", rom, *k), casos))
        velhos = list(ex.map(lambda k: filho("igual", antiga, *k), casos))
    for w in (False, True):
        for oc in (100, 400, 500):
            sel = [(k, n, v) for k, n, v in zip(casos, novos, velhos) if k[:2] == (w, oc)]
            nome = f"{'Wide' if w else 'normal'} {oc}%"
            parados = [k[2:] for k, n, _ in sel if n["laco"] < 60]
            if parados:
                falhas.append(f"{nome}: laço parado em {parados}")
            if oc == 100:
                ln, lv = (sum(r[i]["laco"] for r in sel) * 1000 / sum(r[i]["vb"] for r in sel) for i in (1, 2))
                print(f"{nome}: {ln:.0f} passadas em 1000 VBlanks (antes {lv:.0f})")
                if ln < lv - PIOR_MAX:
                    falhas.append(f"{nome}: ritmo pior, {ln:.0f} contra {lv:.0f}")
                continue
            ruins = [(k[2], f"{k[3]}P", next((i * 10 for i, (x, y) in enumerate(zip(n["ram"] + n["tela"], v["ram"] + v["tela"]))
                                             if x != y), -1)) for k, n, v in sel if n != v]
            print(f"{nome}: {len(sel) - len(ruins)}/{len(sel)} iguais (RAM, VRAM e tela)")
            if ruins:
                falhas.append(f"{nome}: diferem {ruins[:6]}")

    for w in (False, True):
        tn, tv = [], []
        for _ in range(3):
            for c in FASES_TEMPO:
                tn.append(filho("tempo", rom, w, c))
                tv.append(filho("tempo", antiga, w, c))
        n, v = statistics.median(tn), statistics.median(tv)
        print(f"{'Wide' if w else 'normal'} 500%: {n:.2f} ms por quadro, antes {v:.2f} ({100 * (1 - n / v):.0f}% a menos)")
        if n > v * (1 - GANHO_MIN):
            falhas.append(f"ganho de {100 * (1 - n / v):.0f}%, mínimo {100 * GANHO_MIN:.0f}%")
    if falhas:
        print("FALHOU:\n  " + "\n  ".join(falhas))
        return 1
    print("OK espera dormindo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
