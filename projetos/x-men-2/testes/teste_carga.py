"""Entrada das fases: a tela não fica parada e o desenho do mapa não sai do mapa.

Na v0.14/v0.15 entrar na CloneA5 (43) em 2P parava o jogo ~9 s a 500% e ~46 s a 100%: a câmera do chefe abre com lixo
(no original também) e o SaltoStream levava a coluna/linha de partida do streamer para fora do mapa (NOTAS, "CloneA5 em 2P").
Cada caso é um processo, em 1P e 2P, nos dois núcleos:
- seguida: as 23 fases em ordem, cada uma acabando por si (passa pelas telas entre fases);
- ordem N: as fases em ordem ao acaso, pela RAM, com a 43 entrando três vezes (depois de fases diferentes);
- continua: grava o save na 43, liga de novo e entra pelo CONTINUE da pausa da Sibéria;
- lixo: a câmera da arena da 43 ($FFC6DE) levada para fora do mapa e de volta; o terreno fica certo depois.
Em cada entrada: o contador de VBlank ($FFC7F0) para no máximo PARADO_MAX quadros, o ponto de partida do streamer fica
no mapa. --medir mostra também quando a câmera sai dele. CPU Speed por MD_OC (sem ele, 100%).
python teste_carga.py [ROM] [--medir]; CARGA_LOTES=2 ordens por caso; CARGA_CASOS=ordem,lixo filtra; sai 0/1.
"""
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import teste_save as save  # noqa: E402
import xm2  # noqa: E402

PARADO_MAX = 40         # quadros com o VBlank parado numa entrada (o original chega a 17 na 43 a 100%)
EXTRA_W, EXTRA_H = 0xFFC7A2, 0xFFC7A0       # g_FgMapExtraW/H: mapa - 512 / mapa - 256
STREAM_X, STREAM_Y = 0xFFC736, 0xFFC734     # g_FgStreamX/Y
ROLA_X, ROLA_Y = 0xFFC73E, 0xFFC73C         # g_FgScrollX/Y
ARENA_Y = 0xFFC6DE                          # g_SceneVar3B22: y da câmera na arena da 43


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


class Entrada:
    """Roda quadro a quadro e guarda, por cena, o maior VBlank parado e as saídas do mapa."""
    def __init__(self, md):
        self.md, self.ult, self.n = md, -1, 0
        self.dados = {}

    def zera(self):
        self.ult, self.n = -1, 0

    def run(self, *b):
        md = self.md
        md.run(1, *b)
        c, v = md.r16(xm2.CENA), md.r32(xm2.VBLANK)
        self.n = 0 if v != self.ult else self.n + 1
        self.ult = v
        d = self.dados.setdefault(c, {"parado": 0, "stream": 0, "camera": 0, "abre": None})
        d["parado"] = max(d["parado"], self.n)
        if c in xm2.FASES:
            w, h = s16(md.r16(EXTRA_W)), s16(md.r16(EXTRA_H))
            x, y = s16(md.r16(ROLA_X)), s16(md.r16(ROLA_Y))
            if w > 0 and not (-64 <= s16(md.r16(STREAM_X)) <= w + 512 and -64 <= s16(md.r16(STREAM_Y)) <= max(h, 0) + 320):
                d["stream"] += 1
            fora = w > 0 and not (-64 <= x <= w + 256 and -64 <= y <= max(h, 0) + 96)
            if fora:
                d["camera"] += 1
                d["abre"] = d["abre"] or (x, y, md.r16(xm2.QUADRO_FASE))

    def ate_fase(self, c, n=9000):
        novo = False
        for i in range(n):
            self.run(*(("B",) if i % 40 < 3 else ()))
            if self.md.r16(xm2.CENA) == c and self.md.r16(xm2.QUADRO_FASE) < 20:
                novo = True
            if novo and 40 < self.md.r16(xm2.QUADRO_FASE) < 200:
                return
        raise RuntimeError(f"não chegou à cena {c} (está na {self.md.r16(xm2.CENA)})")


def ir(e, c):
    e.md.w16(xm2.CENA, c - 1)
    e.md.w8(xm2.CENA_FIXADA, 0)
    e.md.w16(xm2.CENA_FIM, 1)
    e.ate_fase(c)


def um(rom, wide, nj, caso, semente):
    md = xm2.abrir_wide(rom) if wide else xm2.abrir(rom)
    if caso == "continua":
        sram = os.environ["CARGA_SRAM"]
        if semente:                         # 2ª ligada: entra pelo CONTINUE
            md.load_sram(Path(sram).read_bytes())
            xm2.entrar(md)
            assert save.pausa(md), "a pausa da Sibéria não abriu o CONTINUE"
            e = Entrada(md)
            md.press("A", 3)
            e.ate_fase(43)
            assert md.r8(save.SV_CARREGOU) == 1
            assert md.r8(xm2.VIVOS) == nj, f"vivos {md.r8(xm2.VIVOS)}"
            return e
    xm2.entrar(md, nj == 2)
    md.run(60)
    e = Entrada(md)
    if caso == "continua":
        ir(e, 43)
        Path(sram).write_bytes(md.sram())
        assert save.registro(md)["cena"] == 43
    elif caso == "seguida":
        fases = list(xm2.FASES)
        for c in fases[1:]:
            md.w8(xm2.CENA_FIXADA, 0)
            md.w16(xm2.CENA_FIM, 1)
            e.ate_fase(c)
    elif caso == "ordem":
        r = random.Random(semente)
        ordem = [c for c in xm2.FASES if c not in (0, 43)]
        r.shuffle(ordem)
        for i in (7, 15, len(ordem)):
            ordem.insert(i, 43)
        for c in ordem:
            ir(e, c)
            for _ in range(r.randint(0, 60)):
                e.run()
    else:
        ir(e, 43)
        certo = md.r16(ARENA_Y)
        assert certo == 0x598, f"arena em y {certo}"
        margem = 40 if wide else 0          # o núcleo normal não desenha as faixas do Wide
        assert not sum(xm2.terreno(md, margem)[:3]), "terreno já errado antes do lixo"
        ruim = 0
        for d in (27540, -27540, 27284, 15360, -20000, 32000):
            e.dados[43].update(camera=0)
            md.w16(ARENA_Y, d & 0xFFFF)
            for _ in range(6):
                e.run()
            ruim += e.dados[43]["camera"] == 0      # o lixo tem de ter chegado à rolagem
            md.w16(ARENA_Y, certo)
            for _ in range(20):
                e.run()
            erradas = sum(xm2.terreno(md, margem)[:3])
            assert not erradas, f"lixo {d}: terreno errado em {erradas} células"
        assert not ruim, "a câmera da arena não passou pelo lixo: o caso não testa nada"
    return e


def roda(rom, k, medir):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, CARGA_SRAM=str(Path(tmp) / "s.bin"))
        linhas = []
        for s in ((0, 1) if k[2] == "continua" else (k[3],)):
            p = subprocess.run([sys.executable, __file__, rom, "--um", str(k[0]), str(k[1]), k[2], str(s)], env=env,
                               capture_output=True, text=True, timeout=3000)
            if p.returncode:
                return None, p.stderr.strip().splitlines()[-1:]
            linhas.append(eval(p.stdout.strip().splitlines()[-1]))
    return linhas[-1], None


def main():
    a = sys.argv[1:]
    rom = a[0] if a and not a[0].startswith("--") else str(xm2.ROM_MOD)
    if "--um" in a:
        i = a.index("--um")
        print(um(rom, a[i + 1] == "True", int(a[i + 2]), a[i + 3], int(a[i + 4])).dados)
        return 0
    medir = "--medir" in a
    quais = os.environ.get("CARGA_CASOS", "seguida,ordem,continua,lixo").split(",")
    lotes = int(os.environ.get("CARGA_LOTES", 2))
    casos = [(w, nj, c, s) for w in (False, True) for nj in (1, 2) for c in quais
             for s in (range(lotes) if c == "ordem" else (0,))]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda k: roda(rom, k, medir), casos))
    ruins = 0
    for k, (d, erro) in zip(casos, res):
        nome = f"{'Wide' if k[0] else 'normal'} {k[1]}P {k[2]}{'' if k[2] != 'ordem' else ' ' + str(k[3])}"
        if erro is not None:
            ruins += 1
            print(f"FALHA {nome}: {erro}")
            continue
        maus = {c: v for c, v in d.items() if c in xm2.FASES and (v["parado"] > PARADO_MAX or v["stream"])}
        ruins += bool(maus)
        print(f"{'FALHA' if maus else 'ok   '} {nome}: {sum(c in xm2.FASES for c in d)} fases, VBlank parado no máx. "
              f"{max(v['parado'] for v in d.values())}, na 43 {d.get(43, {}).get('parado', '-')}"
              + (f" {maus}" if maus else ""))
        if medir:
            print("   parado:", {c: v["parado"] for c, v in d.items()})
            print("   câmera fora do mapa:", {c: (v["camera"], v["abre"]) for c, v in d.items() if v["camera"]})
    return 1 if ruins and not medir else 0


if __name__ == "__main__":
    sys.exit(main())
