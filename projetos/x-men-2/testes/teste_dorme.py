"""Espera dormindo (STOP no NovoWaitVBlank): o jogo nunca pode dormir para sempre.

O perigo: o STOP só acorda com interrupção. Em cada processo, nos dois núcleos, com e sem Frameskip, confere que o
contador de VBlank ($FFC7F0) nunca fica parado mais de PARADO quadros (carregar fase desliga a V-int por um tempo) e
que o jogo chega aonde devia:
- ciclo: do boot sem controle (Sibéria, logos, título, demos), com resets em pontos ao acaso;
- cenas: todas as fases em ordem ao acaso, trocadas no meio da luta, com pausa, fileira de troca e 2P;
- estado: savestate salvo e carregado em qualquer quadro (o núcleo pode guardar a CPU dormindo).
CPU Speed por MD_OC (sem ele, 100%). python teste_dorme.py [ROM]; DORME_LOTES=3 sementes por caso; sai 0/1.
"""
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import robo  # noqa: E402
import teste_sonda as sonda  # noqa: E402
import xm2  # noqa: E402
from mdtest import NUCLEO  # noqa: E402

PARADO = 400            # entrar numa fase para no máximo ~50 quadros a 100% (teste_carga.py)


class Vigia:
    def __init__(self, rom, wide, fs, r):
        pre = "genesis_plus_gx_wide_" if wide else "genesis_plus_gx_"
        self.md = sonda.MDPula(rom, pad=6, nucleo=xm2.NUCLEO_WIDE if wide else NUCLEO,
                               opcoes={pre + "frameskip": "auto" if fs else "disabled"})
        self.pular = sonda.padrao(r) if fs else sonda.sempre(False)
        self.ult, self.parado, self.maior, self.quadros = -1, 0, 0, 0

    def run(self, n, *b):
        md = self.md
        for _ in range(n):
            if md.aviso:
                p = next(self.pular)
                md.aviso(True, 0 if p else 60, p)
            md.run(1, *b)
            v = md.r32(xm2.VBLANK)
            self.parado = 0 if v != self.ult else self.parado + 1
            self.ult, self.maior, self.quadros = v, max(self.maior, self.parado), self.quadros + 1
            if self.parado > PARADO:
                raise RuntimeError(f"VBlank parado {self.parado} quadros, cena {md.r16(xm2.CENA)}, quadro {self.quadros}")

    def ate(self, cond, n, o_que, *b):
        for i in range(n):
            if cond(self.md):
                return
            self.run(1, *(b if i % 30 < 3 else ()))
        raise RuntimeError(f"não chegou: {o_que} (cena {self.md.r16(xm2.CENA)})")


def em_fase(md):
    return md.r16(xm2.CENA) in xm2.FASES and md.r16(xm2.QUADRO_FASE) > 20 and md.r8(xm2.P1_CHAR) != 0xFF


def espera_fase(v, c):
    """O contador da fase guarda o valor da anterior até a nova carregar: só vale depois de zerar e subir."""
    v.ate(lambda m: m.r16(xm2.CENA) == c and m.r16(xm2.QUADRO_FASE) < 20, 8000, f"cena {c} carregar", "B")
    v.ate(lambda m: m.r16(xm2.CENA) == c and m.r16(xm2.QUADRO_FASE) > 30, 8000, f"cena {c} andar")


def joga(v, r, n, nj):
    while n > 0:
        k = r.randint(3, 20)
        b = [p + x for p in ("", "2:")[:nj] for x, q in (("LEFT", .3), ("RIGHT", .5), ("B", .4), ("A", .3), ("C", .3))
             if r.random() < q]
        robo.cura(v.md)
        v.run(k, *b)
        n -= k


def um(rom, wide, fs, caso, semente):
    r = random.Random(semente * 100 + len(caso))
    v = Vigia(rom, wide, fs, r)
    md = v.md
    if caso == "ciclo":
        v.run(5000)
        for _ in range(25):
            md.reset()
            v.parado = 0
            v.run(r.randint(1, 500))
        md.reset()
        v.ate(em_fase, 1500, "Sibéria depois dos resets")
        return v
    v.ate(em_fase, 1500, "Sibéria")
    v.run(3, "B")
    v.run(40)
    nj = 1 + semente % 2
    if nj == 2:
        v.ate(lambda m: m.r8(xm2.VIVOS) == 2, 900, "2P", "2:START")
    if caso == "cenas":
        ordem = list(xm2.FASES)
        r.shuffle(ordem)
        for c in ordem:
            joga(v, r, r.randint(60, 200), nj)
            for b in ("START", "Z"):                 # pausa e fileira de troca: abre, espera, fecha
                v.run(3, b)
                v.run(r.randint(5, 60))
                v.run(3, b)
                v.run(20, *(("B",) if b == "Z" else ()))
            if c:
                md.w16(xm2.CENA, c - 1)
                md.w8(xm2.CENA_FIXADA, 0)
                md.w16(xm2.CENA_FIM, 1)
                espera_fase(v, c)
    else:
        for c in (0, 21, 39):
            if c:
                md.w16(xm2.CENA, c - 1)
                md.w8(xm2.CENA_FIXADA, 0)
                md.w16(xm2.CENA_FIM, 1)
                espera_fase(v, c)
            for _ in range(60):
                joga(v, r, r.randint(1, 20), nj)
                s = md.save_state()
                v.run(r.randint(1, 30))
                md.load_state(s)
                v.parado = 0
            l0 = md.r16(xm2.QUADRO_FASE)
            v.run(120)
            if (md.r16(xm2.QUADRO_FASE) - l0) & 0xFFFF < 30:
                raise RuntimeError(f"laço parado depois dos savestates, cena {c}")
    return v


def roda(rom, k):
    p = subprocess.run([sys.executable, __file__, rom, "--um", *map(str, k)], capture_output=True, text=True, timeout=1500)
    return (p.returncode == 0, (p.stdout if p.returncode == 0 else p.stderr).strip().splitlines()[-1:])


def main():
    a = sys.argv[1:]
    rom = a[0] if a else str(xm2.ROM_MOD)
    if len(a) > 1:
        v = um(rom, a[2] == "True", a[3] == "True", a[4], int(a[5]))
        print(v.quadros, v.maior)
        return 0
    lotes = int(os.environ.get("DORME_LOTES", 3))
    casos = [(w, f, c, s) for w in (False, True) for f in (False, True) for c in ("ciclo", "cenas", "estado")
             for s in range(lotes)]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda k: roda(rom, k), casos))
    ruins = 0
    for c in ("ciclo", "cenas", "estado"):
        sel = [(k, r) for k, r in zip(casos, res) if k[2] == c]
        bons = [r[1][0].split() for _, r in sel if r[0]]
        print(f"{c}: {len(bons)}/{len(sel)} processos, {sum(int(b[0]) for b in bons)} quadros, "
              f"VBlank parado no máx. {max((int(b[1]) for b in bons), default=0)}")
        for k, r in sel:
            if not r[0]:
                ruins += 1
                print(f"  FALHA {'Wide' if k[0] else 'normal'} frameskip={k[1]} {c}/{k[3]}: {r[1]}")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
