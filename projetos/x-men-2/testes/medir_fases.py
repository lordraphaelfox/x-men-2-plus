"""Mede cada fase: ritmo do laço (passagens de lógica por 60 VBlanks), travamento e troca de cena.

Uso: python medir_fases.py [ROM] [--oc 400] [--dois] [--wide] [--quadros 1500] [--fases 0,2,4] [--json saida.json]
Um processo por fase (o núcleo é um por processo); roda em paralelo.
O jogador fica com vida cheia (escrita a cada 30 quadros) e joga um roteiro fixo:
anda para a direita, pula, ataca e às vezes volta.
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402


def roteiro(i):
    """Entrada do quadro i: direita, pulo a cada 50, ataque a cada 23, esquerda em 1 de cada 8 trechos."""
    b = ["LEFT" if (i // 120) % 8 == 7 else "RIGHT"]
    if i % 50 < 12:
        b.append("B")
    if i % 23 < 4:
        b.append("A")
    if i % 97 < 6:
        b.append("C")
    return b


def uma(rom, cena, oc, dois, quadros, wide=False):
    if wide:
        opc = {"genesis_plus_gx_wide_overclock": str(oc)} if oc else {}
        md = xm2.abrir_wide(rom, opcoes=opc)
    else:
        opc = {"genesis_plus_gx_overclock": str(oc)} if oc else {}
        md = xm2.abrir(rom, opcoes=opc)
    xm2.entrar(md, dois)
    if cena:
        xm2.ir_para_cena(md, cena)
    md.run(200)   # overclock só pega depois de ~100 quadros; deixa a fase assentar
    laco = xm2.Laço(md)
    janelas, maior_parada, cenas = [], 0, set()
    lf0, vb0, qj0 = md.r16(xm2.QUADRO_FASE), md.r32(xm2.VBLANK), md.r32(xm2.QUADRO_JOGO)
    jogo = []   # ritmo de jogo: quadros de jogo (+1 por passada, +2 com passo duplo) por segundo
    for i in range(quadros):
        bt = roteiro(i)
        if dois:
            bt += ["2:" + b for b in roteiro(i + 37)]
        md.run(1, *bt)
        if i % 30 == 0:
            md.w16(xm2.P1 + xm2.O_VIDA, 0x700)
            if dois:
                md.w16(xm2.P2 + xm2.O_VIDA, 0x700)
        maior_parada = max(maior_parada, laco.ok())
        cenas.add(md.r16(xm2.CENA))
        if i % 60 == 59:
            lf, vb, qj = md.r16(xm2.QUADRO_FASE), md.r32(xm2.VBLANK), md.r32(xm2.QUADRO_JOGO)
            janelas.append(((lf - lf0) & 0xFFFF, vb - vb0))
            if vb > vb0:
                jogo.append((qj - qj0) * 60 / (vb - vb0))
            lf0, vb0, qj0 = lf, vb, qj
    ritmo = [a * 60 / b for a, b in janelas if b]

    def seguidas(lim):
        m = n = 0
        for r in ritmo:
            n = n + 1 if r < lim else 0
            m = max(m, n)
        return m
    return {"cena": cena, "nome": xm2.FASES.get(cena), "oc": oc, "dois": dois,
            "ritmo_min": round(min(ritmo), 1) if ritmo else 0,
            "ritmo_med": round(sum(ritmo) / len(ritmo), 1) if ritmo else 0,
            "janelas_lentas": sum(1 for r in ritmo if r < (29 if dois else 50)),
            "jogo_min": round(min(jogo), 1) if jogo else 0,
            "jogo_med": round(sum(jogo) / len(jogo), 1) if jogo else 0,
            "seg50": seguidas(50), "seg25": seguidas(25),   # máx. de segundos seguidos abaixo de 50 / 25
            "maior_parada": maior_parada, "cenas": sorted(cenas),
            "pos": xm2.pos(md), "vivos": md.r8(xm2.VIVOS)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default=str(xm2.ROM_ORIGINAL))
    ap.add_argument("--oc", type=int, default=0)
    ap.add_argument("--dois", action="store_true")
    ap.add_argument("--quadros", type=int, default=1500)
    ap.add_argument("--fases", default="")
    ap.add_argument("--wide", action="store_true", help="núcleo Genesis Plus GX Wide (400 px)")
    ap.add_argument("--json", default="")
    ap.add_argument("--uma", type=int, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.uma is not None:
        print(json.dumps(uma(a.rom, a.uma, a.oc, a.dois, a.quadros, a.wide)))
        return
    fases = [int(x) for x in a.fases.split(",")] if a.fases else list(xm2.FASES)

    def roda(c):
        cmd = [sys.executable, __file__, a.rom, "--uma", str(c), "--oc", str(a.oc), "--quadros", str(a.quadros)]
        if a.dois:
            cmd.append("--dois")
        if a.wide:
            cmd.append("--wide")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            return {"cena": c, "erro": (r.stdout + r.stderr)[-400:]}

    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(roda, fases))
    for r in res:
        print(json.dumps(r, ensure_ascii=False))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    main()
