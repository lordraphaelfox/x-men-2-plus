"""Caça a glitches de overclock (passo 1): o mesmo jogo a 100/200/300/400/500% de CPU tem de dar
a mesma RAM e a mesma tela, passada a passada da lógica, nos dois núcleos (Genesis Plus GX e Wide).

Como: um estado salvo a 100% no começo de cada fase (1P ou 2P) é carregado em cada CPU Speed; a
entrada é função do número da passada (QUADRO_FASE), não do quadro, então mesmo com lentidão a 100%
a lógica recebe a mesma sequência. A cada passada grava hash da RAM (sem pilha e contadores de
VBlank), hash da tela (s) e da tela sem as faixas laterais da vista larga (c); a cada 30 passadas, hash da VRAM (tabela de sprites em $F000 e o resto) e
da CRAM, e hashes da RAM em blocos de 256 bytes (para dizer ONDE divergiu).

Uso:
  python caca_overclock.py estado ROM NUCLEO CENA DOIS SAIDA.state
  python caca_overclock.py rodar ROM NUCLEO OC ESTADO PASSADAS SAIDA.jsonl
  python caca_overclock.py tudo ROM [--passadas 1500] [--nucleos gx,wide] [--ocs 100,200,300,400,500]
     [--fases 0,2,...] [--jobs 8] [--dir saida/caca]   -> relatório no stdout e em DIR/relatorio.txt
NUCLEO = gx | wide.
"""
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402

BIN = xm2.RAIZ / "ferramentas" / "bin" / "libretro"
NUCLEOS = {
    "gx": (BIN / "genesis_plus_gx_libretro.dll", "genesis_plus_gx_overclock"),
    "wide": (BIN / "wide" / "genesis_plus_gx_wide_libretro.dll", "genesis_plus_gx_wide_overclock"),
}
# RAM que muda com o tempo de CPU e não com a lógica: pilha (endereços de retorno da interrupção
# empilhados em pontos diferentes) e contadores de VBlank / espera.
PILHA = (0xFFA000, 0xFFC518)
IGNORA = [(0xFFC7F0, 4), (0xFFC7F8, 1), (0xFFC7F4, 4)]


def abrir(rom, nucleo, oc):
    dll, opt = NUCLEOS[nucleo]
    env_oc = os.environ.pop("MD_OC", None)   # a opção vai explícita
    md = xm2.MD(rom, pad=6, nucleo=dll, opcoes={opt: str(oc)})
    if env_oc:
        os.environ["MD_OC"] = env_oc
    return md


def ram_logica(md):
    r = bytearray(md.ram())
    a, b = PILHA[0] - 0xFF0000, PILHA[1] - 0xFF0000
    r[a:b] = bytes(b - a)
    for ad, n in IGNORA:
        o = ad - 0xFF0000
        r[o:o + n] = bytes(n)
    return bytes(r)


def h(b):
    return hashlib.sha1(b).hexdigest()[:10]


def entrada(n, dois):
    """Roteiro de combate pelo número da passada: anda, bate (B), pula (C), especial (A)."""
    t = n % 360
    bt = []
    if t < 120:
        bt.append("RIGHT")
    elif 180 <= t < 260:
        bt.append("LEFT")
    if t % 10 < 3:
        bt.append("B")
    if t % 90 in range(40, 46):
        bt.append("C")
    if 300 <= t < 340:
        bt.append("A")
    if dois:
        bt += ["2:" + b for b in bt if b not in ("LEFT", "RIGHT")] + (["2:LEFT"] if "RIGHT" in bt else ["2:RIGHT"] if "LEFT" in bt else [])
    return bt


def cmd_estado(rom, nucleo, cena, dois, saida):
    md = abrir(rom, nucleo, 100)
    xm2.entrar(md, dois)
    if cena != 0:
        xm2.ir_para_cena(md, cena)
        if dois:   # o P2 sai na troca? garante os dois de novo só se a fase deixar
            pass
    md.run(30)
    Path(saida).write_bytes(md.save_state())
    print(json.dumps(dict(cena=md.r16(xm2.CENA), vivos=md.r8(xm2.VIVOS), p1=md.r8(xm2.P1_CHAR), p2=md.r8(xm2.P2_CHAR))))


def cmd_rodar(rom, nucleo, oc, estado, passadas, saida):
    md = abrir(rom, nucleo, oc)
    md.load_state(Path(estado).read_bytes())
    dois = md.r8(xm2.VIVOS) == 2
    n0 = md.r16(xm2.QUADRO_FASE)
    ult = n0
    out = open(saida, "w")
    quadros, parado = 0, 0
    cena0 = md.r16(xm2.CENA)
    while True:
        n = md.r16(xm2.QUADRO_FASE)
        p = (n - n0) & 0xFFFF
        if p >= passadas or parado > 600:
            break
        md.run(1, *entrada(p, dois))
        quadros += 1
        n2 = md.r16(xm2.QUADRO_FASE)
        if n2 == n:
            parado += 1
            continue
        parado = 0
        p2 = (n2 - n0) & 0xFFFF
        img = md.image()
        meio = img.crop((40, 0, 360, 224)) if img.width == 400 else img   # sem as faixas da vista larga
        rec = {"p": p2, "q": quadros, "r": h(ram_logica(md)), "s": md.screen_hash(), "c": h(meio.tobytes()),
               "cena": md.r16(xm2.CENA), "vivos": md.r8(xm2.VIVOS)}
        if p2 % 30 == 0:
            vr = md.vram()
            rec["sat"] = h(vr[0xF000:0xF280])
            rec["vram"] = h(vr)
            rec["cram"] = h(bytes(str(md.cram()), "ascii"))
            ram = ram_logica(md)
            rec["blocos"] = [h(ram[i:i + 256])[:6] for i in range(0, 0x10000, 256)]
        out.write(json.dumps(rec) + "\n")
    out.write(json.dumps({"fim": True, "quadros": quadros, "parado": parado, "cena0": cena0,
                          "cena": md.r16(xm2.CENA)}) + "\n")
    out.close()


def ler(arq):
    recs, fim = {}, None
    for l in open(arq):
        d = json.loads(l)
        if "fim" in d:
            fim = d
        else:
            recs[d["p"]] = d
    return recs, fim


def comparar(base, outro):
    """Primeira passada em que RAM, tela, sprites, VRAM ou CRAM divergem (só onde os dois têm)."""
    res = {}
    for chave in ("r", "s", "c", "sat", "vram", "cram"):
        for p in sorted(base):
            if p in outro and chave in base[p] and chave in outro[p] and base[p][chave] != outro[p][chave]:
                res[chave] = p
                break
    blocos = None
    if "r" in res:
        for p in sorted(base):
            if p >= res["r"] and "blocos" in base[p] and p in outro and "blocos" in outro[p]:
                blocos = [hex(0xFF0000 + i * 256) for i, (a, b) in enumerate(zip(base[p]["blocos"], outro[p]["blocos"])) if a != b]
                res["blocos_em"] = p
                break
    return res, blocos


def cmd_tudo(rom, passadas, nucleos, ocs, fases, jobs, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    me = str(Path(__file__).resolve())

    def roda(args):
        r = subprocess.run([py, me] + [str(a) for a in args], capture_output=True, text=True, timeout=3600)
        return r.returncode, r.stdout[-400:] + r.stderr[-800:]

    casos = [(nc, c, d) for nc in nucleos for c in fases for d in (False, True)]
    with ThreadPoolExecutor(jobs) as ex:
        est = list(ex.map(lambda k: roda(["estado", rom, k[0], k[1], int(k[2]),
                                          pasta / f"{k[0]}_{k[1]:02}_{'2p' if k[2] else '1p'}.state"]), casos))
        for k, (rc, txt) in zip(casos, est):
            if rc:
                print("estado falhou", k, txt)
        trab = [(k, oc) for k in casos for oc in ocs]
        res = list(ex.map(lambda t: roda(["rodar", rom, t[0][0], t[1],
                                          pasta / f"{t[0][0]}_{t[0][1]:02}_{'2p' if t[0][2] else '1p'}.state",
                                          passadas,
                                          pasta / f"{t[0][0]}_{t[0][1]:02}_{'2p' if t[0][2] else '1p'}_{t[1]}.jsonl"]), trab))
        for t, (rc, txt) in zip(trab, res):
            if rc:
                print("rodar falhou", t, txt)
    linhas = []
    ref = 400 if 400 in ocs else ocs[-1]
    for nc, c, d in casos:
        nome = f"{nc}_{c:02}_{'2p' if d else '1p'}"
        try:
            base, fb = ler(pasta / f"{nome}_{ref}.jsonl")
        except FileNotFoundError:
            linhas.append(f"{nome}: sem dados")
            continue
        partes = []
        for oc in ocs:
            if oc == ref:
                continue
            try:
                o, fo = ler(pasta / f"{nome}_{oc}.jsonl")
            except FileNotFoundError:
                partes.append(f"{oc}%: sem dados")
                continue
            diff, blocos = comparar(base, o)
            trav = fo and fo["parado"] > 600
            partes.append(f"{oc}%: {len(o)} passadas/{fo['quadros'] if fo else '?'} quadros"
                          + (" TRAVOU" if trav else "")
                          + (f" difere {diff}" + (f" blocos {blocos[:8]}" if blocos else "") if diff else " igual"))
        linhas.append(f"{nome} ({xm2.FASES.get(c, c)}) ref {ref}%: {len(base)} passadas/{fb['quadros'] if fb else '?'} quadros"
                      + (" TRAVOU" if fb and fb['parado'] > 600 else "") + " | " + "; ".join(partes))
    txt = "\n".join(linhas)
    (pasta / "relatorio.txt").write_text(txt, encoding="utf-8")
    print(txt)


def main():
    a = sys.argv[1:]
    if a[0] == "estado":
        cmd_estado(a[1], a[2], int(a[3]), a[4] == "1", a[5])
    elif a[0] == "rodar":
        cmd_rodar(a[1], a[2], int(a[3]), a[4], int(a[5]), a[6])
    elif a[0] == "tudo":
        def opt(n, d):
            return a[a.index(n) + 1] if n in a else d
        cmd_tudo(a[1], int(opt("--passadas", "1500")), opt("--nucleos", "gx,wide").split(","),
                 [int(x) for x in opt("--ocs", "100,200,300,400,500").split(",")],
                 [int(x) for x in opt("--fases", ",".join(str(c) for c in xm2.FASES)).split(",")],
                 int(opt("--jobs", "8")), Path(opt("--dir", str(AQUI / "saida" / "caca"))))


if __name__ == "__main__":
    main()
