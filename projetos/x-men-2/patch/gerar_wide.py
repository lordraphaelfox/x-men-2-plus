"""Gera patch/wide_cortes.inc: os pontos do X-Men 2 que dependem da largura da tela (320 px).

Mapa: a lista de pontos do port do crabsmack (xmen2-pc, MIT; docs/NOTES.md "E5: 16:9" e as
macros VIEW_/ACT_/HUD_ em game/c). Aqui cada ponto vira um remendo do mesmo tamanho que troca
a constante por uma variável de RAM (endereço curto $FFFFxx). As variáveis são preenchidas no
boot por DetectaWide (wide.asm) a partir da tabela WsTabela: base + mult * margem, margem 0 no
núcleo normal (tudo igual ao original) e 40 no Genesis Plus GX Wide (400 px).

Padrões (conferidos byte a byte; o que não bate é erro):
  cmpi.w #K,Dn            -> cmp.w  (VAR).w,Dn                (4 bytes)
  cmpi.l #K,Dn            -> cmp.l  (VARL).w,Dn ; nop          (6)
  add.l  #K,Dn            -> add.l  (VARL).w,Dn ; nop          (6)
  moveq #K,Dk / cmp.l Dn,Dk [/ addq.w #q,a7] / Bcc
                          -> cmp.l (VARL).w,Dn [/ addq] / Bcc trocado (bge<->ble, bgt<->blt)
  move.w #K,d16(An)       -> move.w (VAR).w,d16(An)            (6)
  move.b #1,d16(a5)       -> move.b (VAR).w,d16(a5)            (6)
Rodar: python projetos/x-men-2/patch/gerar_wide.py (escreve wide_cortes.inc ao lado).
"""
from pathlib import Path
import struct, sys

AQUI = Path(__file__).resolve().parent
ROM = (AQUI.parents[2] / "roms" / "X-Men 2 - Clone Wars (USA, Europe).bin").read_bytes()
FUNCS = sorted(int(p.stem, 16) for p in (AQUI.parent / "ref" / "xmen2disasm" / "src" / "f").glob("*.asm"))

def w(a): return struct.unpack(">H", ROM[a:a + 2])[0]
def sw(a): return struct.unpack(">h", ROM[a:a + 2])[0]
def sl(a): return struct.unpack(">i", ROM[a:a + 4])[0]
def fim(f): return FUNCS[FUNCS.index(f) + 1]

# ---- variáveis: nome -> (endereço, base, mult, long?) ----
VARS = {}
BASE_RAM = 0xFF40      # $FFFF40..: tabela de variáveis (wide.asm usa $FFFF00-$FFFF3F)
APELIDO = {(-0x20, -1, False): "WSV_ESQ20", (0x140, 1, False): "WSV_DIR", (-0x20, -1, True): "WSV_ESQ20L",
           (0x140, 1, True): "WSV_DIRL", (-8, -1, False): "WSV_ESQ8", (-8, -1, True): "WSV_ESQ8L",
           (-0x10, -1, True): "WSV_ESQ10L", (0x60, -1, False): "WSV_HESQ", (0x1C0, 1, False): "WSV_HDIR"}
def var(base, mult, longo=False, nome=None):
    nome = nome or APELIDO.get((base, mult, longo)) or f"WSV_{'L' if longo else 'W'}{base & 0xFFFFFFFF:X}_{'M' if mult < 0 else 'P'}{abs(mult)}"
    if nome not in VARS:
        prox = BASE_RAM + sum(4 if v[3] else 2 for v in VARS.values())
        if longo and prox & 1: prox += 1
        VARS[nome] = (prox, base, mult, longo)
    return nome

out = []        # linhas de asm
rel = []        # relatório
def remendo(a, tam, linhas, nota):
    out.append(f"        remendo ${a:06X}, {tam}               ; {nota}")
    out.extend(f"        {l}" for l in linhas)
    out.append("        fimremendo")
    rel.append(f"${a:06X} {nota}")

SWAP = {0xC: 0xF, 0xF: 0xC, 0xE: 0xD, 0xD: 0xE}   # bge ble bgt blt

def cmpiw(a, k, mult):
    """cmpi.w #k,Dn em a -> cmp.w (VAR).w,Dn"""
    op = w(a)
    assert op & 0xFFF8 == 0x0C40 and w(a + 2) == k & 0xFFFF, f"${a:06X}: não é cmpi.w #{k},Dn ({op:04X} {w(a+2):04X})"
    n = op & 7
    v = var(k if k < 0x8000 else k - 0x10000, mult)
    remendo(a, 4, [f"cmp.w   ({v}).w,d{n}"], f"cmpi.w #{k:#x},d{n}")

def cmpil(a, k, mult):
    op = w(a)
    assert op & 0xFFF8 == 0x0C80 and sl(a + 2) == k, f"${a:06X}: não é cmpi.l #{k},Dn"
    n = op & 7
    v = var(k, mult, True)
    remendo(a, 6, [f"cmp.l   ({v}).w,d{n}", "nop"], f"cmpi.l #{k:#x},d{n}")

def addl(a, k, mult, nome=None):
    op = w(a)
    assert op & 0xF1FF == 0xD0BC and sl(a + 2) == k, f"${a:06X}: não é add.l #{k},Dn ({op:04X})"
    n = (op >> 9) & 7
    v = var(k, mult, True, nome)
    remendo(a, 6, [f"add.l   ({v}).w,d{n}", "nop"], f"add.l #{k:#x},d{n}")

def moveqcmp(a, mult):
    """moveq #K,Dk / cmp.l Dn,Dk [/ addq.w #q,a7] / Bcc -> cmp.l (VAR).w,Dn [...] / Bcc trocado"""
    op = w(a)
    assert op & 0xF100 == 0x7000, f"${a:06X}: não é moveq"
    k = (op & 0xFF) - (0x100 if op & 0x80 else 0)
    dk = (op >> 9) & 7
    c = w(a + 2)
    assert c & 0xF1F8 == 0xB080 and (c >> 9) & 7 == dk, f"${a:06X}+2: não é cmp.l Dn,D{dk} ({c:04X})"
    n = c & 7
    b = a + 4
    meio = []
    if w(b) & 0xF1FF == 0x504F:      # addq.w #q,a7 (não mexe nas flags)
        q = (w(b) >> 9) & 7 or 8
        meio = [f"addq.w  #{q},sp"]
        b += 2
    bc = w(b)
    assert bc & 0xF000 == 0x6000 and (bc >> 8) & 0xF in SWAP, f"${b:06X}: Bcc esperado ({bc:04X})"
    cc = (bc >> 8) & 0xF
    v = var(k, mult, True)
    novo_op = (bc & 0xF0FF) | (SWAP[cc] << 8)
    tam = b - a + 2
    linhas = [f"cmp.l   ({v}).w,d{n}"] + meio + [f"dc.w    ${novo_op:04X}             ; Bcc trocado ({bc:04X})"]
    remendo(a, tam, linhas, f"moveq #{k},d{dk} / cmp.l d{n},d{dk} / Bcc")

def movew(a, k, mult, nome=None):
    """move.w #k,d16(An) -> move.w (VAR).w,d16(An)"""
    op = w(a)
    assert op & 0xF1FF == 0x317C and w(a + 2) == k & 0xFFFF, f"${a:06X}: não é move.w #{k:#x},d(An) ({op:04X} {w(a+2):04X})"
    an = (op >> 9) & 7
    d = sw(a + 4)
    v = var(k if k < 0x8000 else k - 0x10000, mult, False, nome)
    remendo(a, 6, [f"move.w  ({v}).w,({d},a{an})"], f"move.w #{k:#x},({d:#x},a{an})")

def achar(f, padrao, ini=None, fim_=None):
    """endereços onde os bytes 'padrao' (hex) aparecem na função f (alinhados)."""
    p = bytes.fromhex(padrao.replace(" ", ""))
    a0 = ini or f
    a1 = fim_ or fim(f)
    return [a for a in range(a0, a1 - len(p) + 1, 2) if ROM[a:a + len(p)] == p]

# =====================================================================================
# 1. Cortes de desenho (VIEW_L/VIEW_R do port): x de tela entre -K e 320.
# Pares "cmpi.w #-K,Dn / Bcc / cmpi.w #$140,Dn" e as formas longas. Só o x; o y (até $E0) fica.
DESENHO = ["017506", "01C282", "026AA0", "037BFE", "039E94", "03A2F4", "04E3F6", "04E644",
           "077988", "0ABF3A", "0BA8FA", "0BEA74", "0BF680", "0BFE6C", "111BAA", "1182D4",
           "11BE72", "11E9CC", "1219FE", "1375DA", "13DBD8", "13E14A", "13E6EE", "13EE20",
           "158AF8", "158C0E"]
ESQ = {0xFFE0: -0x20, 0xFFF8: -8, 0xFFF0: -0x10}
pulados = []
for nome in DESENHO:
    f = int(nome, 16)
    a, e = f, fim(f)
    while a < e:
        op = w(a)
        # cmpi.w #$140,Dn (direita) e o par esquerdo logo antes (cmpi.w #-K,Dn / Bcc.s)
        if op & 0xFFF8 == 0x0C40 and w(a + 2) == 0x140:
            n = op & 7
            if w(a - 6) == 0x0C40 | n and w(a - 4) in ESQ and w(a - 2) & 0xF000 == 0x6000 and w(a - 2) & 0xFF:
                cmpiw(a - 6, w(a - 4), -1)
            elif w(a - 8) == 0x0C40 | n and w(a - 6) in ESQ and w(a - 4) & 0xFF00 in (0x6F00, 0x6D00) and w(a - 4) & 0xFF == 0:
                cmpiw(a - 8, w(a - 6), -1)    # Bcc.w
            else:
                pulados.append(f"${a:06X} cmpi.w #$140,d{n} sem par esquerdo")
            cmpiw(a, 0x140, +1)
            a += 4
            continue
        if op & 0xFFF8 == 0x0C80 and sl(a + 2) == 0x140:
            cmpil(a, 0x140, +1)
            a += 6
            continue
        # moveq #-K,Dk / cmp.l Dn,Dk: x se a próxima constante comparada for $140 (não $E0)
        if op & 0xF100 == 0x7000 and (op & 0xFF) in (0xE0, 0xF8, 0xF0) and w(a + 2) & 0xF1F8 == 0xB080 \
                and (w(a + 2) >> 9) & 7 == (op >> 9) & 7:
            b, prox = a + 4, None
            while b < min(e, a + 40):
                if w(b) & 0xFFF8 in (0x0C80, 0x0C40) or w(b) == 0x0C6E:
                    k2 = sl(b + 2) if w(b) & 0xFFF8 == 0x0C80 else w(b + 2)
                    if k2 in (0x140, 0xE0):
                        prox = k2
                        break
                b += 2
            if prox == 0x140:
                moveqcmp(a, -1)
            elif prox is None:
                pulados.append(f"${a:06X} moveq #{op & 0xFF:#x}: sem constante depois")
            a += 4
            continue
        a += 2

# 111BAA: x numa variável da pilha: moveq #-$20,d0 / cmp.w (-$12,a6),d0 / bge  e  cmpi.w #$140,(-$12,a6) / bge
# (cuidados à mão em wide.asm: Sonda111BAA)

# =====================================================================================
# 2. Emissores genéricos de sprite (coordenadas de hardware, $60..$1C0 = tela 0..320 com folga de 32)
EMISSORES = ["1FB6D6", "1FB9B8", "1FBC76", "1FBE1A", "1FD5A0"]
for nome in EMISSORES:
    f = int(nome, 16)
    a, e = f, fim(f)
    achou = 0
    while a < e:
        op = w(a)
        if op & 0xFFF8 == 0x0C40 and w(a + 2) == 0x1C0:
            n = op & 7
            if w(a - 6) == 0x0C40 | n and w(a - 4) == 0x60:
                cmpiw(a - 6, 0x60, -1)
            else:
                pulados.append(f"${a:06X} cmpi.w #$1C0 sem par $60")
            cmpiw(a, 0x1C0, +1)
            achou += 1
        a += 2
    if not achou:
        pulados.append(f"{nome}: nenhum $1C0")

# Spr_Draw ($1FB346): o teste "inteiro na tela" compara a direita com câmera + 320; no Wide força
# o caminho com corte por peça (variável 320 no normal, -$8000 no Wide).
for a in achar(0x1FB346, "D2BC 0000 0140"):
    addl(a, 0x140, 0, "WSV_SPRDRAW")

# =====================================================================================
# 3. Testes de "na tela" que decidem o jogo (ACT_ do port, modo de jogo largo): direita +M.
ATIVA = ["05B65A", "05B98C", "05BD92", "081D08", "0BF9EA", "11D2C6", "1340D0", "1F1A2E"]
for nome in ATIVA:
    f = int(nome, 16)
    a, e = f, fim(f)
    while a < e:
        op = w(a)
        if op & 0xFFF8 == 0x0C80 and sl(a + 2) == 0x140:
            cmpil(a, 0x140, +1); a += 6; continue
        if op & 0xF1FF == 0xD0BC and sl(a + 2) == 0x140:
            addl(a, 0x140, +1); a += 6; continue
        a += 2

# =====================================================================================
# 4. Janelas de nascimento/ativação (Level_Load $1F98A8): move.w #K,g_*Win*(a5) só as de x.
JANELAS = [(0xFF80, -1), (0x1C0, +1), (0xFF00, -1), (0x240, +1), (0xFF9C, -1), (0x1A4, +1), (0xFFA6, -1), (0x19A, +1)]
f = 0x1F98A8
pos = achar(f, "3B7C FF80")[0]
for i, (k, m) in enumerate(JANELAS):
    pass
# as 16 instruções em sequência: esq, dir, topo, base para spawn, despawn, deact, act
a = pos
for grupo in range(4):
    for j, campo in enumerate(("esq", "dir", "topo", "base")):
        op = w(a)
        assert op == 0x3B7C, f"${a:06X}: move.w #,d(a5) esperado"
        k = w(a + 2)
        d = sw(a + 4)
        if campo in ("esq", "dir"):
            m = -1 if campo == "esq" else +1
            v = var(k if k < 0x8000 else k - 0x10000, m)
            remendo(a, 6, [f"move.w  ({v}).w,({d},a5)"], f"janela {grupo} {campo} #{k:#x}")
        a += 6

# =====================================================================================
# 5. HUD (Level_FrameLoop $1FA124): P1 encosta na borda esquerda, P2 na direita.
for k, m in ((0xA5, -1), (0x8F, -1), (0x97, -1), (0x17A, +1), (0x1A1, +1), (0x16D, +1), (0x191, +1)):
    for a in achar(0x1FA124, f"317C {k:04X} 0006"):
        movew(a, k, m)

# =====================================================================================
# 6. Streamer do mapa: faixa estreita (44 colunas) desligada no Wide; margem $B8 - 2M.
# Level_Load: move.b #1,g_MapStreamNarrow(a5); Level_LoadMaps e SiberiaB1_PreLoad: move.b #1,g_BgNarrow(a5)
for f, disp in ((0x1F98A8, -0x13F0), (0x1F5788, -0x13EE), (0x0FCC6A, -0x13EE)):
    pad = f"1B7C 0001 {disp & 0xFFFF:04X}"
    hits = achar(f, pad)
    assert len(hits) == 1, (hex(f), hits)
    v = var(1, 0, False, "WSV_ESTREITO")
    remendo(hits[0], 6, [f"move.b  ({v}+1).w,({disp},a5)"], "faixa estreita (1 normal, 0 Wide)")
for a in achar(0x15F1F8, "343C 00B8"):          # move.w #$B8,d2
    v = var(0xB8, -2)
    remendo(a, 4, [f"move.w  ({v}).w,d2"], "margem do streamer $B8 - 2M")

# ---- saída ----
linhas = ["; Gerado por patch/gerar_wide.py: não editar à mão.", ""]
for nome, (ad, base, mult, longo) in VARS.items():
    linhas.append(f"{nome:<24} equ     $FFFF{ad & 0xFF:02X}   ; {'long' if longo else 'word'} {base:#x} {mult:+d}*M")
tab = ["; Gerado por patch/gerar_wide.py: não editar à mão.", "WsTabela:                       ; endereço, base (long), mult, tamanho (2/4)"]
for nome, (ad, base, mult, longo) in VARS.items():
    tab.append(f"        dc.w    ${ad:04X}")
    tab.append(f"        dc.l    {base}")
    tab.append(f"        dc.w    {mult}, {4 if longo else 2}")
tab.append("        dc.w    0                ; fim")
(AQUI / "wide_tabela.inc").write_text("\n".join(tab) + "\n", encoding="utf8")
linhas.append("")
cab = "\n".join(linhas)
fim_ram = BASE_RAM + sum(4 if v[3] else 2 for v in VARS.values()) + 1
assert fim_ram <= 0xFFE0, hex(fim_ram)
(AQUI / "wide_cortes.inc").write_text(cab + "\n" + "\n".join(out) + "\n", encoding="utf8")
print(f"{len(rel)} remendos, {len(VARS)} variáveis ($FFFF{BASE_RAM & 0xFF:02X}-$FFFF{fim_ram & 0xFF:02X})")
for p in pulados:
    print("PULADO:", p)
if "-v" in sys.argv:
    print("\n".join(rel))
