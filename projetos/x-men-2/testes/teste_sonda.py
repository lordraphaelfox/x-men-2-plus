"""Detecção do núcleo Wide (DetectaWide, wide.asm): ligar e resetar, com e sem Frameskip, nos 2 núcleos.

O Frameskip "auto" do núcleo pula quadros quando o RetroArch avisa que o áudio vai faltar (callback 62 do
libretro); quadro pulado não é desenhado e não liga a colisão de sprites. No aparelho de teste isso fez a v0.14 rodar como
4:3 dentro dos 400 px (sondas $8C8C). Reset no meio da fase: sobra dos sprites do jogo (sondas $AC00).
Confere, depois de cada boot: a sonda terminou (mágico $5741), margem 40 no Wide e 0 no normal.

Casos (um processo cada):
- ligar/<semente>: boot com quadros pulados ao acaso (1-30 pulados, 1-4 desenhados); semente 0 = sem Frameskip,
  1 = áudio faltando o tempo todo (o núcleo desenha 1 quadro em cada 61).
- reset/<semente>: RESETS resets em sequência, em pontos ao acaso do boot, da abertura e de três fases.
- resetfs/<semente>: idem, com quadros pulados ao acaso durante a sonda.
CPU Speed por MD_OC (sem ele, 100%). python teste_sonda.py [ROM]; sai 0 se passou.
SONDA_N=20 boots com Frameskip por núcleo; SONDA_LOTES=4 processos de reset por núcleo e tipo.
"""
import collections
import ctypes as C
import json
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402
from mdtest import MD, NUCLEO  # noqa: E402

RESETS = 30
FASES = (0, 21, 39)
AVISO = C.CFUNCTYPE(None, C.c_bool, C.c_uint, C.c_bool)   # (ativo, ocupação %, vai faltar)
ESPERA = 420                                              # quadros até a sonda ter de acabar (a desistência é em 180 por sonda)


class MDPula(MD):
    """MD com o aviso de áudio do RetroArch: pula(True) faz o núcleo pular o próximo quadro."""
    aviso = None
    pulados = 0

    def _env(self, cmd, data):
        if cmd & 0xFFFF == 62:
            p = C.cast(data, C.POINTER(C.c_void_p))[0] if data else None
            self.aviso = AVISO(p) if p else None
            return True
        if cmd & 0xFFFF == 63:
            return True
        return super()._env(cmd, data)

    def _video_cb(self, data, w, h, pitch):
        self.pulados += not data
        super()._video_cb(data, w, h, pitch)

    def quadro(self, pula):
        if self.aviso:
            self.aviso(True, 0 if pula else 60, pula)
        self.run(1)


def padrao(r):
    while True:
        for _ in range(r.randint(1, 30)):
            yield True
        for _ in range(r.randint(1, 4)):
            yield False


def espera_sonda(md, pular):
    """Roda até o mágico; devolve (margem, sondas em hex, quadros) ou margem None se a sonda não acabou."""
    for f in range(ESPERA):
        md.quadro(next(pular))
        if md.r16(xm2.WS_MAGICO) == 0x5741:
            return md.r16(xm2.WS_M), f"{md.r16(0xFFFF06):04X}", f
    return None, f"{md.r16(0xFFFF06):04X}", ESPERA


def sempre(v):
    while True:
        yield v


def um(rom, wide, caso, semente):
    r = random.Random(semente * 1000 + 7)
    pre = "genesis_plus_gx_wide_" if wide else "genesis_plus_gx_"
    fs = caso == "resetfs" or (caso == "ligar" and semente > 0)
    md = MDPula(rom, pad=6, nucleo=xm2.NUCLEO_WIDE if wide else NUCLEO,
                opcoes={pre + "frameskip": "auto" if fs else "disabled"})
    if caso == "ligar":
        pular = sempre(semente == 1) if semente < 2 else padrao(r)
        out = [espera_sonda(md, pular)]
        if fs and not md.pulados:
            raise RuntimeError("o núcleo não pulou nenhum quadro: a simulação do Frameskip não funcionou")
        return out
    espera_sonda(md, sempre(False))
    xm2.entrar(md)
    estados = []
    for cena in FASES:
        if cena:
            xm2.ir_para_cena(md, cena)
        estados.append(md.save_state())
    out, antes = [], md.pulados
    for i in range(RESETS):
        md.load_state(estados[i % len(estados)])
        if i % 10 == 9:                       # reset logo depois de outro: no boot ou na abertura
            md.reset()
            md.run(r.randint(1, 240))
        else:
            for _ in range(r.randint(1, 6)):
                md.run(r.randint(1, 40), *r.choice([("RIGHT",), ("LEFT",), ("C", "RIGHT"), ("B",), ("A",), ()]))
        md.w16(xm2.WS_MAGICO, 0)              # a RAM sobrevive ao reset
        md.w16(xm2.WS_M, 0x7777)
        md.reset()
        out.append(espera_sonda(md, padrao(r) if fs else sempre(False)))
    if fs and md.pulados == antes:
        raise RuntimeError("o núcleo não pulou nenhum quadro: a simulação do Frameskip não funcionou")
    return out


def roda(rom, wide, caso, semente):
    p = subprocess.run([sys.executable, __file__, rom, "--um", "wide" if wide else "normal", caso, str(semente)],
                       capture_output=True, text=True)
    return json.loads(p.stdout) if p.returncode == 0 else p.stderr.strip()[-300:]


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    if len(sys.argv) > 2:
        print(json.dumps(um(rom, sys.argv[3] == "wide", sys.argv[4], int(sys.argv[5]))))
        return 0
    n, lotes = int(os.environ.get("SONDA_N", 20)), int(os.environ.get("SONDA_LOTES", 4))
    casos = [(w, c, s) for w in (True, False)
             for c, ss in (("ligar", range(n + 1)), ("reset", range(lotes)), ("resetfs", range(lotes))) for s in ss]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda c: roda(rom, *c), casos))
    ruins, tab = 0, collections.defaultdict(lambda: [0, 0, 0, collections.Counter()])
    for (w, c, s), r in zip(casos, res):
        t = tab[("Wide" if w else "normal", "ligar sem Frameskip" if (c, s) == ("ligar", 0) else
                 {"ligar": "ligar com Frameskip", "reset": "resetar", "resetfs": "resetar com Frameskip"}[c])]
        if isinstance(r, str):
            print(f"ERRO {c}/{s}: {r}")
            ruins += 1
            continue
        for margem, sondas, quadros in r:
            t[0] += 1
            t[2] = max(t[2], quadros)
            if margem != (40 if w else 0):
                t[1] += 1
                t[3][f"M={margem} ${sondas}"] += 1
    for (nuc, c), (tot, falhas, qmax, sinais) in tab.items():
        ruins += falhas
        print(f"{'ok   ' if not falhas else 'FALHA'} {nuc:6} {c:22} {tot - falhas}/{tot} certos, sonda em até {qmax} quadros",
              dict(sinais) or "")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
