"""Passo 4: vista larga (núcleo Genesis Plus GX Wide, 400 px) e câmera nova.

Casos (um processo cada, em paralelo):
- detecção: núcleo normal -> margem 0; Wide -> margem 40 (mágico $5741 nos dois).
- as 23 fases no Wide com Wolverine (X-Men fixo: o sorteio muda com a sonda do boot), roteiro de
  medir_fases (anda à direita, pula, ataca), vida reescrita:
  laço anda; plano A desenhado certo nas faixas laterais (xm2.terreno, só onde o meio também está
  certo); objetos não nascem dentro da vista (faixas de 40 px, longe da borda de cima); objeto
  numa faixa tem sprite perto dele; sprites por linha (limite de 20 da VDP); câmera sem tranco
  (|dx| <= CAM_VMAX por quadro fora dos saltos) e o jogador sempre dentro dos 400 px.
- chefes (Magneto, Apocalypse, Tusk, Brood) em 1P e 2P no Wide; Magneto passa do estado que espera
  a câmera chegar em x $750 (no Wide a câmera para 40 px antes do fim).
- câmera: look-ahead x vira para o lado em que anda, y desce na queda; em 2P os dois ficam na vista.
- telas fixas (título, Cerebro, sala de 320 px AvalonA2), pela VRAM: nas faixas, as colunas
  do plano A e do B são o espelho (bit $800, ordem invertida) das 5 colunas da borda da imagem 4:3, e
  nenhum sprite cai só numa faixa (fora das salas de fase).
- FinalText (44) e créditos (45): faixas só pretas na tela e vazias nos planos A e B, centro desenhado,
  nenhum sprite só numa faixa (v0.19).
- título: a animação troca a tela ~25 vezes por segundo como no original (a cada 4 quadros, com piscadas
  de 1/3); confere a taxa e o maior intervalo (framerate do título, a 100% e com MD_OC).
Rodar: python teste_wide.py [ROM]. Sai 0 se passou.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import xm2  # noqa: E402
from medir_fases import roteiro  # noqa: E402

CAMERA = 0xFFCC4A      # g_Camera
CAM_VMAX, CAM_PULO = 16, 200         # iguais a wide.asm
SPRITES = 0xFFE226                   # g_SpriteTable (cópia da SAT, links)
MAGNETO_ESPERA = 0x0377D6            # MagnetoBoss_StateWaitCamera ($5C do objeto = estado)
INVISIVEIS = {0x017AF4}                # FarAcolyte_StateWaitOnScreen: sem quadro até chegar perto do meio
LIMITE = {False: 20, True: 25}         # sprites por linha: VDP 20; o núcleo Wide desenha 25 (medido pelo bit 6 do status)
# Filhos de outros objetos, que nascem onde o pai está (tiros, itens largados): não contam como nascimento
FILHOS = {0x11E6EC, 0x139180, 0x117C28, 0x117F3C, 0x117EB8, 0x117FC0, 0x117D28, 0x117CA2, 0x117E32, 0x117DAE}
# SavageA4: partes do chefe, nascem onde ele está (a arena vai até x 576, dentro da faixa): BioBalls, SavageBigBio, foguete
FILHOS_CENA = {33: {0x1203AC, 0xBD30C, 0x133CFC}}
# CloneA5: o chefe (Brood) é desenhado no plano A e a arena rola sozinha; o mapa de blocos não descreve
# a tela (no port também falha no 4:3). Conferido por imagem: faixas certas.
SEM_TERRENO = {43}
DMA_N, DMA_FILA = 0xFFFA4C, 0xFFFA5C   # g_DmaQueueCount, g_DmaQueue ($18 bytes por pedido, sem limite)
WS_RAM = 0xFFFF00                     # RAM do mod: a fila não pode chegar aqui
CHEFES = {17: "Magneto", 23: "Apocalypse", 33: "Tusk", 43: "Brood"}
ESPELHO = {"titulo": None, "1": 1, "13": 13}   # telas fixas; 13 (AvalonA2) é sala de fase
PRETAS = (44, 45)   # FinalText e créditos: faixas só pretas (v0.19; antes o espelho repetia o texto do fim)
TITULO_TAXA, TITULO_INTERVALO = 22, 8     # original: 25,5 trocas/s, maior intervalo 5 quadros


def vdp(md):
    """(VRAM, registradores) do savestate (Genesis Plus GX 1.7: VRAM, CRAM $80, VSRAM $80, registradores)."""
    from mdtest import VRAM_NO_STATE as b
    st = md.save_state()
    raw = st[b:b + 0x10000]
    vram = bytearray(0x10000)
    vram[0::2], vram[1::2] = raw[1::2], raw[0::2]
    return bytes(vram), st[b + 0x10100:b + 0x10120]


def _w(v, a):
    return v[a] << 8 | v[a + 1]


def espelho_erros(md, sprites_tambem=True):
    """Células das faixas que não são o espelho da borda 4:3 (planos A e B) e sprites só nas faixas."""
    vram, reg = vdp(md)
    if reg[0xB] & 3:                                  # rolagem por linha/célula: não é tela fixa
        return None, 0
    erros = 0
    for plano, base in ((0, reg[2] << 10), (1, reg[4] << 13)):
        hs = _w(vram, (reg[0xD] << 10) + 2 * plano)
        c0 = ((-hs) & 511) >> 3
        for r in range(32):
            cel = lambda c: _w(vram, base + 2 * (r * 64 + (c & 63)))
            for i in range(5):
                erros += cel(c0 - 1 - i) != cel(c0 + i) ^ 0x800
                erros += cel(c0 + 40 + i) != cel(c0 + 39 - i) ^ 0x800
    spr = 0
    if sprites_tambem:
        i = 0
        for _ in range(80):
            a = (reg[5] & 0x7F) * 0x200 + 8 * i
            y, tam, lk, x = _w(vram, a) & 0x3FF, vram[a + 2], vram[a + 3] & 0x7F, _w(vram, a + 6) & 0x1FF
            larg, alt = ((tam >> 2 & 3) + 1) * 8, ((tam & 3) + 1) * 8
            if y + alt > 128 and y < 128 + 224 and (88 < x + larg <= 128 or 448 <= x < 488):
                spr += 1
            if not lk:
                break
            i = lk
    return erros, spr


def sprites(ram):
    """[(x_hw, y_hw, w, h)] seguindo os links da tabela."""
    out, j = [], 0
    for _ in range(80):
        o = (SPRITES & 0xFFFF) + 8 * j
        y = (ram[o] << 8 | ram[o + 1]) & 0x3FF
        sz, ln = ram[o + 2], ram[o + 3] & 0x7F
        x = (ram[o + 6] << 8 | ram[o + 7]) & 0x1FF
        out.append((x, y, ((sz >> 2) & 3) * 8 + 8, (sz & 3) * 8 + 8))
        j = ln
        if j == 0:
            break
    return out


def por_linha(spr):
    cont = [0] * 224
    for x, y, w, h in spr:
        for yy in range(max(0, y - 128), min(224, y - 128 + h)):
            cont[yy] += 1
    return cont


def jogar(md, quadros, dois=False, cena=None):
    """Roteiro fixo medindo tudo. Devolve dict de métricas."""
    M = md.r16(xm2.WS_M)
    larg = 320 + 2 * M
    laco = xm2.Laço(md)
    r = dict(parado=0, terreno_lado=0, terreno_meio=0, terreno_n=0, nasc_faixa=[], faixa=0, sem_spr=[],
             linmax=0, lin20=0, lin_vis=0, dma_max=0, ram_ok=True, centro=0, centro_sem=0, dx_max=0, trancos=0, fora=0, magneto_espera=False, magneto_passou=False,
             lx_max=0, lx_min=0, ly_max=0, cenas=[])
    vistos = set(xm2.objetos(md))
    apagados = set()     # objetos já sem sprite no miolo: se seguem assim na faixa, a culpa não é da faixa
    ult_cx, espera = md.r16(xm2.CAM_X), set()
    pend_dx = ant_cx = None
    trava = None
    for i in range(quadros + 900):
        if i >= quadros and not (r["magneto_espera"] and not r["magneto_passou"]):
            break                        # quadros extras só para o Magneto que começou a esperar no fim
        bt = roteiro(i)
        if dois:
            bt += ["2:" + b for b in roteiro(i + 37)]
        md.run(1, *bt)
        if i % 30 == 0:
            md.w16(xm2.P1 + xm2.O_VIDA, 0x700)
            if dois:
                md.w16(xm2.P2 + xm2.O_VIDA, 0x700)
        p_laco = laco.ok()               # conta só na fase do caso (embaixo): a carga da seguinte para o laço
        r["dma_max"] = max(r["dma_max"], md.r16(DMA_N))
        if md.r16(xm2.WS_MAGICO) != 0x5741 or md.r16(xm2.WS_M) != M:
            r["ram_ok"] = False
        c = md.r16(xm2.CENA)
        if c not in r["cenas"]:
            r["cenas"].append(c)
        if cena is not None and c != cena:
            continue                     # fase acabou (fim de trecho): o resto não vale
        # (chefe_33_2: com o pulo do passo 7 o roteiro 2P vence o chefe e a carga da cena 34 para o laço 93 quadros)
        r["parado"] = max(r["parado"], p_laco)
        cx, cy = md.r16(xm2.CAM_X), md.r16(xm2.CAM_Y)
        # o passo de cada quadro só é contado no seguinte: um pulo de 1 quadro que volta ao mesmo x
        # (trava da arena do chefe da CloneA5 em 2P; o original faz igual, medido em 14/12) não é tranco
        volta = pend_dx is not None and cx == ant_cx and pend_dx > CAM_VMAX
        if pend_dx is not None and not volta:
            if pend_dx <= CAM_PULO:
                r["dx_max"] = max(r["dx_max"], pend_dx)
                r["trancos"] += pend_dx > CAM_VMAX
        pend_dx, ant_cx = (None if volta else abs(cx - ult_cx)), ult_cx
        # no quadro em que a trava do x muda o jogo atualiza a câmera duas vezes (AvalonA4: 1 + 16 px)
        t = md.r8((md.r32(CAMERA) & 0xFFFFFF) + 0x4B) & 1
        if trava is not None and t != trava and pend_dx and CAM_VMAX < pend_dx <= CAM_VMAX + 2:
            pend_dx = CAM_VMAX
        trava = t
        ult_cx = cx
        lx, ly = xm2._s16(md.r16(xm2.CAM_LX)) >> 8, xm2._s16(md.r16(xm2.CAM_LY)) >> 8
        r["lx_max"], r["lx_min"], r["ly_max"] = max(r["lx_max"], lx), min(r["lx_min"], lx), max(r["ly_max"], ly)
        for p in (xm2.P1, xm2.P2) if dois else (xm2.P1,):
            px = (md.r32(p + xm2.O_X) >> 8) - cx + M
            r["fora"] += not (0 <= px < larg)
        ob = xm2.objetos(md)
        for o in ob:
            if o in vistos:
                continue
            p, cl = o
            sx = (md.r32(p + 8) >> 8) - cx + M
            sy = (md.r32(p + 12) >> 8) - cy
            if (0 <= sx < M or 320 + M <= sx < larg) and 48 <= sy < 224 and cl not in FILHOS | FILHOS_CENA.get(c, set()):
                r["nasc_faixa"].append((hex(cl), sx, sy, i))
        vistos = set(ob)
        for p, cl in ob:
            est = md.r32(p + 0x5C)
            if est == MAGNETO_ESPERA:
                espera.add(p)
                r["magneto_espera"] = True
            elif p in espera:
                r["magneto_passou"] = True
        if i % 4 == 0:
            ram = md.ram()
            spr = sprites(ram)
            cont = por_linha(spr)
            r["linmax"] = max(r["linmax"], max(cont))
            r["lin20"] += sum(1 for n in cont if n > LIMITE[bool(M)])
            v0, v1 = 128 - M, 448 + M
            cv = por_linha([sp for sp in spr if sp[0] + sp[2] > v0 and sp[0] < v1])
            r["lin_vis"] += sum(1 for n in cv if n > LIMITE[bool(M)])
            if M:
                for p, cl in ob:
                    if md.r32(p + 0x5C) in INVISIVEIS:
                        continue
                    sx = (md.r32(p + 8) >> 8) - cx + M
                    sy = (md.r32(p + 12) >> 8) - cy
                    if 48 <= sy < 224 and M + 8 <= sx < 320 + M - 8:      # miolo: a mesma conta, como base
                        r["centro"] += 1
                        hx = sx + 88
                        sem = not any(x - 32 <= hx <= x + w + 32 and y - 192 <= sy <= y - 128 + h + 64
                                      for x, y, w, h in spr)
                        r["centro_sem"] += sem
                        (apagados.add if sem else apagados.discard)(p)
                    if (8 <= sx < M or 320 + M <= sx < larg - 8) and 48 <= sy < 224:
                        r["faixa"] += 1
                        hx = sx + 88
                        if any(x - 32 <= hx <= x + w + 32 and y - 192 <= sy <= y - 128 + h + 64
                               for x, y, w, h in spr):
                            apagados.discard(p)
                        elif p not in apagados:
                            # (SentinelsB2: objeto $134214 para de se desenhar ainda no miolo e entra assim na faixa
                            # com o roteiro do passo 7; não conta)
                            r["sem_spr"].append((hex(cl), sx, sy, i))
        if i % 100 == 50 and cena not in SEM_TERRENO:
            e, m, d, n = xm2.terreno(md, M)
            if e + d:                    # a VRAM vai no VBlank seguinte: só conta o que continua errado
                md.run(2)
                e, m, d, n = xm2.terreno(md, M)
            r["terreno_n"] += 1
            if m == 0:
                r["terreno_lado"] += e + d
                if e + d:
                    r.setdefault("terreno_onde", []).append((i, e, d, md.r16(xm2.CAM_X), md.r16(0xFFC73E), md.r16(0xFFC734)))
            else:
                r["terreno_meio"] += 1
    n_sem = len(r["sem_spr"])
    r["sem_spr"] = r["sem_spr"][:8] + [None] * max(0, n_sem - 8)
    return r


def caso_espelho(nome, rom):
    alvo = nome.split("_")[1]
    md = xm2.abrir_wide(rom)
    sala = alvo == "13"
    if alvo == "titulo":
        md.run(2600)                                  # sem botão: Sibéria, logos, título (~2460-3360)
    else:
        xm2.entrar(md)
        md.w16(xm2.CENA, ESPELHO[alvo] - 1)
        md.w8(xm2.CENA_FIXADA, 0)
        md.w16(xm2.CENA_FIM, 1)
        if sala:
            xm2.esperar_fase(md, ESPELHO[alvo])
        else:
            md.run_until(lambda m: m.r16(xm2.CENA) == ESPELHO[alvo], 600)
            md.run(90)
    amostras, ruins, spr, cenas, transit = 0, [], 0, set(), 0
    for k in range(40):
        md.run(15, *((("RIGHT",) if k % 8 < 4 else ("LEFT",)) if sala else ()))
        erros, s = espelho_erros(md, not sala)
        if erros is None:
            continue
        cenas.add(md.r16(xm2.CENA))
        if erros:                                     # a imagem nova chega às faixas em até 2 quadros; na sala
            transit += 1                              # com a câmera andando, o espelho fica 1 passo atrás
            for _ in range(6 if sala else 1):        # sala: até 60 quadros para a câmera parar
                md.run(10 if sala else 2)
                erros, s = espelho_erros(md, not sala)
                if not erros:
                    break
            if erros:
                ruins.append((md.frame, erros))
        amostras += 1
        spr += s
    return dict(amostras=amostras, ruins=ruins[:6], n_ruins=len(ruins), spr=spr, cenas=sorted(cenas), transit=transit)


def pretas_erros(md):
    """(pixels não pretos nas faixas, células das faixas (planos A e B) com tile não vazio, pixels não pretos no meio)."""
    img = md.image()
    w, h = img.size
    px = img.load()
    fora = sum(1 for y in range(h) for x in list(range(40)) + list(range(w - 40, w)) if px[x, y] != (0, 0, 0))
    meio = sum(1 for y in range(0, h, 2) for x in range(40, w - 40, 2) if px[x, y] != (0, 0, 0))
    vram, reg = vdp(md)
    cel = 0
    for plano, base in ((0, reg[2] << 10), (1, reg[4] << 13)):
        hs = _w(vram, (reg[0xD] << 10) + 2 * plano)
        c0 = ((-hs) & 511) >> 3
        for r in range(32):
            for i in range(5):
                for c in (c0 - 1 - i, c0 + 40 + i):
                    t = _w(vram, base + 2 * (r * 64 + (c & 63))) & 0x7FF
                    cel += vram[t * 32:t * 32 + 32] != bytes(32)    # tile não vazio (cor 0 = fundo)
    return fora, cel, meio


def caso_pretas(nome, rom):
    alvo = int(nome.split("_")[1])
    md = xm2.abrir_wide(rom)
    xm2.entrar(md)
    md.w16(xm2.CENA, alvo - 1)
    md.w8(xm2.CENA_FIXADA, 0)
    md.w16(xm2.CENA_FIM, 1)
    md.run_until(lambda m: m.r16(xm2.CENA) == alvo, 600)
    md.run(90)
    amostras, ruins, meio_min, spr = 0, [], None, 0
    for k in range(40):
        md.run(15)
        if md.r16(xm2.CENA) != alvo:
            break
        fora, cel, meio = pretas_erros(md)
        _, s = espelho_erros(md)
        spr += s
        meio_min = meio if meio_min is None else min(meio_min, meio)
        if fora or cel:
            ruins.append((md.frame, fora, cel))
        amostras += 1
    return dict(amostras=amostras, ruins=ruins[:6], n_ruins=len(ruins), meio=meio_min, spr=spr)


def caso_titulo(rom):
    md = xm2.abrir_wide(rom)
    md.run_until(lambda m: m.r16(xm2.CENA) == xm2.CENA_LOGO, 3000)
    md.run(1080)                                      # logos (~1080 quadros) até o título
    ant, ult, trocas, maior, n = None, 0, 0, 0, 0
    for f in range(900):
        md.run(1)
        if md.r16(xm2.CENA) != xm2.CENA_LOGO:         # acabou o título (a demo começa)
            break
        n += 1
        h = md.screen_hash()
        if h != ant:
            trocas += 1
            maior = max(maior, f - ult) if f > 30 else maior
            ult = f
        ant = h
    return dict(taxa=trocas * 60 / max(1, n), maior=maior, cena=md.r16(xm2.CENA), n=n)


def caso(nome, rom):
    if nome.startswith("espelho_"):
        return caso_espelho(nome, rom)
    if nome.startswith("pretas_"):
        return caso_pretas(nome, rom)
    if nome == "titulo_fps":
        return caso_titulo(rom)
    if nome.startswith("det_"):
        md = xm2.abrir_wide(rom) if nome == "det_wide" else xm2.abrir(rom)
        md.run(60)
        return dict(M=md.r16(xm2.WS_M), wide=md.r8(xm2.WS_WIDE), magico=md.r16(xm2.WS_MAGICO))
    tipo, cena, n = nome.split("_")
    cena, dois = int(cena), n == "2"
    md = xm2.abrir(rom) if os.environ.get("WIDE_NORMAL") else xm2.abrir_wide(rom)
    xm2.entrar(md, dois)
    if cena:
        xm2.com_xmen(md, xm2.WOLVERINE, cena)
    md.run(60)
    if tipo == "look":
        # anda à direita 150 quadros, depois à esquerda 150; look-ahead x em cada ponta
        md.run(150, "RIGHT")
        a = xm2._s16(md.r16(xm2.CAM_LX)) >> 8
        md.run(90, "LEFT")
        b = xm2._s16(md.r16(xm2.CAM_LX)) >> 8
        return dict(lx_dir=a, lx_esq=b)
    return jogar(md, 2400 if tipo == "chefe" else 1500, dois, cena)


def avaliar(nome, r, falhas):
    def conf(ok, msg):
        print(("OK   " if ok else "FALHA ") + f"{nome}: {msg}")
        if not ok:
            falhas.append(nome)
    if nome == "det_normal":
        conf(r["M"] == 0 and r["wide"] == 0 and r["magico"] == 0x5741, f"núcleo normal: margem {r['M']}")
        return
    if nome == "det_wide":
        conf(r["M"] == 40 and r["wide"] == 1 and r["magico"] == 0x5741, f"núcleo Wide: margem {r['M']}")
        return
    if nome.startswith("pretas_"):
        conf(r["amostras"] >= 20 and r["n_ruins"] == 0,
             f"faixas só pretas (tela e planos A/B) em {r['amostras']} amostras; erradas: {r['n_ruins']} {r['ruins']}")
        conf((r["meio"] or 0) > 500, f"centro desenhado: {r['meio']} pixels (amostra 1/4) no pior quadro")
        conf(r["spr"] == 0, f"sprites só nas faixas: {r['spr']}")
        return
    if nome.startswith("espelho_"):
        conf(r["amostras"] >= 20 and r["n_ruins"] == 0,
             f"faixas espelhadas (A e B) em {r['amostras']} amostras, cenas {r['cenas']}; erradas: {r['n_ruins']} {r['ruins']} "
             f"(atrasadas e corrigidas: {r['transit']})")
        if not nome.endswith("_13"):
            conf(r["spr"] == 0, f"sprites só nas faixas: {r['spr']}")
        return
    if nome == "titulo_fps":
        conf(r["n"] >= 600 and r["taxa"] >= TITULO_TAXA and r["maior"] <= TITULO_INTERVALO,
             f"título: {r['taxa']:.1f} trocas de tela/s (mín. {TITULO_TAXA}), maior intervalo {r['maior']} quadros "
             f"(máx. {TITULO_INTERVALO}) em {r['n']} quadros do título")
        return
    if nome.startswith("look"):
        conf(r["lx_dir"] == 80 and r["lx_esq"] == -80, f"look-ahead x: andando à direita {r['lx_dir']}, à esquerda {r['lx_esq']}")
        return
    conf(r["parado"] < 60, f"laço parado no máximo {r['parado']} quadros; cenas {r['cenas']}")
    conf(r["terreno_lado"] == 0, f"plano A nas faixas: {r['terreno_lado']} células erradas "
         f"({r['terreno_n']} amostras, {r['terreno_meio']} com erro já no meio, fora da conta)")
    # CloneA2: FLYBROODs (classe $134518) entram voando pela faixa com e sem o passo 7 (2 sem, 3 com: o roteiro
    # anda mais rápido com a aceleração e o cancelamento de ataque do passo 7); margem 3
    conf(len(r["nasc_faixa"]) <= 3, f"objetos nascendo dentro das faixas laterais: {r['nasc_faixa'][:4]}")
    taxa = len(r["sem_spr"]) / max(1, r["faixa"])
    base = r["centro_sem"] / max(1, r["centro"])      # objetos sem sprite também no miolo (cenário, invisíveis)
    conf(r["faixa"] == 0 or len(r["sem_spr"]) <= max(3, r["faixa"] * (base + 0.1)),
         f"objeto na faixa sem sprite: {len(r['sem_spr'])}/{r['faixa']} ({taxa:.0%}; no miolo {base:.0%}) {r['sem_spr'][:3]}")
    conf(r["ram_ok"], "RAM do mod ($FFFF00-$FFFF7F) intacta (margem e mágico) o tempo todo")
    conf(DMA_FILA + 0x18 * r["dma_max"] <= WS_RAM, f"fila de DMA: até {r['dma_max']} pedidos (cabem {(WS_RAM - DMA_FILA) // 0x18})")
    conf(r["trancos"] == 0, f"câmera: maior passo {r['dx_max']} px/quadro, {r['trancos']} acima de {CAM_VMAX}")
    # 2P na arena do Apocalypse: o original (320) também perde um jogador da vista (~100 quadros)
    # (passo 7: com o andar mais rápido o roteiro chega a 80 quadros no Apocalypse 2P; o original a 320 ~100)
    conf(r["fora"] <= 100, f"jogador(es) fora dos 400 px em {r['fora']} quadros")
    print(f"     {nome}: sprites por linha máx {r['linmax']}, linhas acima do limite: {r['lin20']}; "
          f"look x {r['lx_min']}..{r['lx_max']}, y até {r['ly_max']}")
    if nome.startswith("chefe_17"):
        conf(not r["magneto_espera"] or r["magneto_passou"],
             f"Magneto: esperou a câmera {r['magneto_espera']}, passou {r['magneto_passou']}")


def main():
    if "--caso" in sys.argv:
        i = sys.argv.index("--caso")
        print(json.dumps(caso(sys.argv[i + 1], sys.argv[i + 2])))
        return 0
    rom = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else str(xm2.ROM_MOD)
    nomes = ["det_normal", "det_wide", "look_25_1"]
    nomes += [f"fase_{c}_1" for c in xm2.FASES]
    nomes += [f"chefe_{c}_{n}" for c in CHEFES for n in (1, 2)]
    nomes += ["fase_2_2", "fase_9_2", "fase_27_2"]          # câmera 2P em fases abertas
    nomes += [f"espelho_{a}" for a in ESPELHO] + [f"pretas_{c}" for c in PRETAS] + ["titulo_fps"]
    so = os.environ.get("WIDE_CASOS")
    if so:
        nomes = [n for n in nomes if any(n.startswith(s) for s in so.split(","))]

    def roda(nome):
        p = subprocess.run([sys.executable, __file__, "--caso", nome, rom], capture_output=True, text=True)
        try:
            return nome, json.loads(p.stdout.strip().splitlines()[-1])
        except Exception:
            return nome, {"erro": (p.stderr or p.stdout)[-600:]}

    falhas = []
    with ThreadPoolExecutor(int(os.environ.get("WIDE_JOBS", 8))) as ex:
        for nome, r in ex.map(roda, nomes):
            if "erro" in r:
                print(f"FALHA {nome}: {r['erro']}")
                falhas.append(nome)
            else:
                avaliar(nome, r, falhas)
    print(f"{len(nomes) - len(set(falhas))}/{len(nomes)} casos ok")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
