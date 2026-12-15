"""Apoio aos testes do X-Men 2: endereços de RAM (ver NOTAS.md) e atalhos até as fases."""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM_ORIGINAL = RAIZ / "roms" / "X-Men 2 - Clone Wars (USA, Europe).bin"
ROM_MOD = Path(__file__).resolve().parents[1] / "build" / "x-men-2-plus.bin"

# RAM (A5 = $200 fixo: -d(a5) = $FF0200 - d). Nomes da disassembly crabsmack/xmen2disasm.
P1 = 0xFFEAA8            # objeto do jogador 1 (g_Player1), $F0 bytes
P2 = 0xFFE9B8            # objeto do jogador 2 (g_Player2)
O_X, O_Y = 0x08, 0x0C    # long 24.8: x, y no mundo (x >> 8 = pixel)
O_VIDA = 0x68            # word: vida; $700 = cheia ao nascer (barras = (v-1)>>8 + 1)
P1_CHAR = 0xFFC644       # byte: 0 Beast 1 Cyclops 2 Gambit 3 Nightcrawler 4 Psylocke 5 Wolverine 6 Magneto, $FF fora
P2_CHAR = 0xFFC645
P1_VIDAS = 0xFFC958      # word: vidas (9 no jogo novo)
P2_VIDAS = 0xFFC956
P1_VIDA_CENA = 0xFFC66C  # word: vida levada de uma cena para a seguinte
P2_VIDA_CENA = 0xFFC66A
CENA = 0xFFCC64          # word: índice em g_SceneTable (0 Sibéria ... 45 créditos)
CENA_FIXADA = 0xFFC93E   # byte: CENA foi escrita direto; o laço de cenas não soma 1 ao fim
CENA_FIM = 0xFFCC66      # word: quadros até a cena acabar (0 = não está acabando)
QUADRO_JOGO = 0xFFCC5E   # long: +1 por quadro de jogo (+2 em 2P)
QUADRO_FASE = 0xFFC7DC   # word: +1 por passagem do laço da fase (Level_FrameLoop)
VBLANK = 0xFFC7F0        # long: +1 por VBlank
CAM_X, CAM_Y = 0xFFCD72, 0xFFCD70   # word: canto superior esquerdo da câmera
VIVOS = 0xFFC920         # byte: jogadores presentes e vivos
PASSO2 = 0xFFC922        # byte: 1 = dois vivos: objetos andam 2 passos por quadro de lógica
PROGRESSO = 0xFFC5A2     # word: flags ($10 cura, $20 99 vidas, $40/$80 cena ant/próx na pausa ...)

# Cenas de fase (os índices pares/ímpares no meio são telas Cerebro e de seleção)
FASES = {
    0: "SiberiaB1", 2: "SentinelsD1", 4: "SentinelsB1", 6: "SentinelsA1", 7: "SentinelsB2",
    9: "AvalonB1", 11: "AvalonB2", 13: "AvalonA2", 15: "AvalonA3", 17: "AvalonA4",
    19: "BaniMazaB2", 21: "BaniMazaA1", 23: "BaniMazaA2", 25: "SavageC1", 27: "SavageB1",
    29: "SavageA2", 31: "SavageA3", 33: "SavageA4", 35: "SpaceB1", 37: "SpaceA1",
    39: "CloneA1", 41: "CloneA2", 43: "CloneA5",
}
CENA_SELECAO = 47
CENA_LOGO = 48           # logos, título e demos (a Sibéria sem botão acaba aqui)
MAGNETO_DESDE = 18       # Magneto entra na seleção quando CENA >= 18 (PlayerSelect_Run)


def abrir(rom=None, **kw) -> MD:
    rom = rom or (sys.argv[1] if len(sys.argv) > 1 else ROM_ORIGINAL)
    return MD(rom, pad=int(os.environ.get("XM_PAD", 6)), **kw)


def vida(md, p=P1):
    return md.r16(p + O_VIDA)


def pos(md, p=P1):
    return md.r32(p + O_X) >> 8, md.r32(p + O_Y) >> 8


def em_fase(md) -> bool:
    return md.r16(CENA) in FASES and md.r8(P1_CHAR) != 0xFF and md.r16(QUADRO_FASE) > 0


def entrar(md, dois=False, max_frames=3000):
    """Do boot até controlar o X-Men na Sibéria. O original cai direto na Sibéria de demonstração com um
    X-Men sorteado e qualquer botão assume o controle (START não: depois da abertura ele pausa). O mod
    também (passo 6; no passo 5 ia antes ao logo/título, caminho que continua aceito aqui)."""
    md.run_until(lambda m: (m.r16(CENA) == 0 and m.r8(P1_CHAR) != 0xFF and m.r16(QUADRO_FASE) > 20)
                 or m.r16(CENA) == CENA_LOGO, max_frames)
    if md.r16(CENA) == CENA_LOGO:
        sair_do_titulo(md, max_frames)
    md.press("B", 3)
    if dois:
        md.run(30)
        md.press_until(lambda m: m.r8(P2_CHAR) != 0xFF and m.r8(VIVOS) == 2, "2:START", 600)
    return md.frame


def sair_do_titulo(md, max_frames=3000):
    """Logo/título (cena 48): aperta START até o jogo começar e espera o P1 na Sibéria."""
    md.press_until(lambda m: m.r16(CENA) != CENA_LOGO, "START", max_frames)
    md.run_until(lambda m: m.r16(CENA) == 0 and m.r8(P1_CHAR) != 0xFF and m.r16(QUADRO_FASE) > 20, max_frames)


def troca_ligada(md) -> bool:
    """Troca dinâmica do passo 5 (troca.asm): pool montado, sem vidas e sem tela de seleção."""
    return md.r16(0xFFFE80) == 0x5850


def escolher(md, xmen, p2=False):
    """Troca dinâmica: abre a fileira (Z, ou START segurado no controle de 3 botões) e leva o cursor
    até `xmen`. Espera ficar 0,5 s parado no chão se preciso. Devolve True se trocou."""
    pre = "2:" if p2 else ""
    char = P2_CHAR if p2 else P1_CHAR
    if md.r8(char) == xmen:
        return True
    tres = os.environ.get("XM_PAD") == "3"
    botao = pre + ("START" if tres else "Z")
    for i in range(400):                # 6 botões: Z reage ao aperto (toque); 3: START seguro
        md.run(1, botao)
        if md.r8(0xFFFEA5) == 1:
            break
        if not tres:
            md.run(1)
    else:
        return False
    for _ in range(8):
        if md.r8(0xFFFEA6) == xmen:
            break
        md.run(2, botao, pre + "RIGHT")
        md.run(2, botao)
    md.run(10)
    return md.r8(char) == xmen


def passar_ate(md, cena, max_frames=4000):
    """Pelas telas entre fases (Cerebro espera um botão): aperta B de vez em quando até a fase `cena`
    começar (só depois de ela zerar o contador da fase)."""
    nova = False
    for i in range(max_frames):
        md.run(1, *(("B",) if i % 40 < 3 else ()))
        if md.r16(CENA) == cena and md.r16(QUADRO_FASE) < 20:
            nova = True
        if nova and md.r16(QUADRO_FASE) > 30:
            return md.frame
    raise TimeoutError(f"não chegou à cena {cena} (está na {md.r16(CENA)})")


def ir_para_cena(md, cena, max_frames=4000):
    """Troca de fase pela RAM: cena atual acaba no próximo quadro e o laço de cenas soma 1.
    Espera a fase nova começar a contar quadros."""
    md.w16(CENA, cena - 1)
    md.w8(CENA_FIXADA, 0)    # se ficou ligada (a seleção liga), o laço não soma 1
    md.w16(CENA_FIM, 1)
    return esperar_fase(md, cena, max_frames)


def esperar_fase(md, cena=None, max_frames=4000):
    """Espera uma fase NOVA começar: QUADRO_FASE fica com o valor velho da cena anterior até a
    fase carregar; só vale depois de ele zerar e voltar a subir."""
    md.run_until(lambda m: (cena is None or m.r16(CENA) == cena) and m.r16(QUADRO_FASE) < 20, max_frames)
    md.run_until(lambda m: m.r16(QUADRO_FASE) > 30, max_frames)
    return md.frame


class Laço:
    """Detector de travamento: o contador do laço da fase (QUADRO_FASE) tem de andar.
    Em pausa ou carregamento ele para; chame ok() a cada quadro e confira parado."""
    def __init__(self, md):
        self.md, self.ult, self.parado = md, md.r16(QUADRO_FASE), 0

    def ok(self):
        v = self.md.r16(QUADRO_FASE)
        self.parado = 0 if v != self.ult else self.parado + 1
        self.ult = v
        return self.parado


# ---------------------------------------------------------------------------
# Apoio do passo 2 (ajustes): escolher X-Men, teletransportar, achar objetos
# ---------------------------------------------------------------------------
# Classe (descritor no +0 do objeto) de cada X-Men, pelo índice de P1_CHAR. Da tabela de saltos
# ($2B9A Beast ... : long em $200 + jt + 2).
CLASSE_XMEN = [0x11339A, 0x11398E, 0x113894, 0x113496, 0x11359A, 0x11369A, 0x11379A]
BEAST, CYCLOPS, GAMBIT, NIGHTCRAWLER, PSYLOCKE, WOLVERINE, MAGNETO = range(7)
NOME_XMEN = ["Beast", "Cyclops", "Gambit", "Nightcrawler", "Psylocke", "Wolverine", "Magneto"]
OBJ_TABELA = 0xFFCD5A    # long: tabela de ponteiros dos objetos (0 = P1, 1 = P2, depois os da fase)
OBJ_QTD = 0xFFEE0E       # word: quantos slots


def com_xmen(md, c, cena):
    """Começa a fase `cena` com o X-Men `c` no P1: o objeto do jogador guarda a classe entre as
    cenas e a fase nova roda o Init dela (registro, gráficos, vida $700)."""
    md.w8(P1_CHAR, c)
    md.write(P1, CLASSE_XMEN[c].to_bytes(4, "big"))
    ir_para_cena(md, cena)
    assert md.r32(P1) == CLASSE_XMEN[c] and md.r8(P1_CHAR) == c, "troca de X-Men não pegou"


def objetos(md, classe=None):
    """[(ponteiro, classe)] dos objetos vivos da fase (sem os jogadores)."""
    t, out = md.r32(OBJ_TABELA), []
    for i in range(2, md.r16(OBJ_QTD)):
        p = md.r32(t + 4 * i) & 0xFFFFFF
        c = md.r32(p) if p else 0
        if 0 < c < 0x200000 and md.r16(p + 4) & 0x8000 and (classe is None or c == classe):
            out.append((p, c))
    return out


def teleporte(md, x, y, p=P1, quadros=120, pular=True):
    """Põe o jogador em (x, y) px e leva a câmera junto (ela anda devagar e só nascem e ficam
    ativos os objetos em volta dela). Parado no chão o jogo devolve o jogador ao chão em que
    estava (posição presa ao segmento): por isso pula antes (C por 4 quadros) e escreve no ar.
    Folga de 100 px em x: a câmera nova deixa o herói a 80 px do centro."""
    if pular:
        md.run(4, "C")
    md.write(p + O_X, (x << 8).to_bytes(4, "big"))
    md.write(p + O_Y, (y << 8).to_bytes(4, "big"))
    folga = 40 if md.r8(0xFFFF31) != 2 else 100     # CAM_PROP
    for _ in range(quadros):
        px, py = pos(md, p)
        if abs(md.r16(CAM_X) - (px - 160)) > folga:
            md.w16(CAM_X, max(0, px - 160))
        if abs(md.r16(CAM_Y) - (py - 140)) > 40:
            md.w16(CAM_Y, max(0, py - 140))
        md.run(1)


# ---------------------------------------------------------------------------
# Apoio do passo 3 (poderes): mapa de blocos sólidos, como o Tile_TestAt lê
# ---------------------------------------------------------------------------
SOLIDO_BG = 0xFFCC36     # byte g_SolidMapIsBg: as sondas usam o mapa do plano B (Sibéria)


def solido(md, x, y):
    """Como Tile_TestAt(..., $4000): o bloco de 32 px em (x, y) do mapa é sólido? Fora do mapa = True."""
    if md.r8(SOLIDO_BG):
        larg, alt, linhas, mapa = 0xFFC786, 0xFFC784, 0xFFC78A, 0xFFC778
    else:
        larg, alt, linhas, mapa = 0xFFC792, 0xFFC788, 0xFFC78E, 0xFFC77C
    cx, cy = x >> 5, y >> 5
    if cx < 0 or cy < 0 or cx >= md.r16(larg) or cy >= md.r16(alt):
        return True
    off = md.r16((md.r32(linhas) & 0xFFFFFF) + 2 * cy) + cx
    return bool(md.r16((md.r32(mapa) & 0xFFFFFF) + 2 * off) & 0x4000)


def mapa_txt(md, x0, y0, x1, y1):
    """Desenho em texto dos blocos sólidos (#) de x0..x1, y0..y1 (px), para investigar."""
    return "\n".join(f"{y:5d} " + "".join("#" if solido(md, x, y) else "." for x in range(x0, x1, 32))
                     for y in range(y0, y1, 32))


# ---------------------------------------------------------------------------
# Apoio do passo 4 (vista larga): núcleo Wide, janela visível, costura do mapa
# ---------------------------------------------------------------------------
NUCLEO_WIDE = RAIZ / "ferramentas" / "bin" / "libretro" / "wide" / "genesis_plus_gx_wide_libretro.dll"
WS_M = 0xFFFF00          # word: margem do mod (0 normal, 40 Wide)
WS_WIDE = 0xFFFF04       # byte: 1 = Wide detectado
WS_MAGICO = 0xFFFF1A     # word: $5741 depois da detecção
CAM_SAIDA_X = 0xFFFF16   # word: saída da câmera nova (x)
CAM_OX = 0xFFFF08        # long 24.8: câmera suavizada
CAM_LX = 0xFFFF10        # word 8.8: look-ahead x
CAM_LY = 0xFFFF12        # word 8.8: look-ahead y
CAM_X, CAM_Y = 0xFFCD72, 0xFFCD70


def abrir_wide(rom=None, **kw) -> MD:
    return abrir(rom, nucleo=NUCLEO_WIDE, **kw)


def _ler16(ram, rom, a):
    a &= 0xFFFFFF
    if a >= 0xFF0000:
        o = a - 0xFF0000
        return ram[o] << 8 | ram[o + 1]
    return rom[a] << 8 | rom[a + 1]


_ROM_CACHE = {}


def terreno(md, margem=40, rom=ROM_ORIGINAL):
    """Compara o plano A na VRAM com o que o mapa de blocos manda desenhar (como Map_PutCol/RowBlockA),
    em cada célula visível numa vista de 320 + 2*margem. Devolve (erros_esq, erros_meio, erros_dir, células).
    Ignora a camada de janela (o HUD é sprite) e blocos com gancho de tile (bits $3800)."""
    if rom not in _ROM_CACHE:
        _ROM_CACHE[rom] = Path(rom).read_bytes()
    romb = _ROM_CACHE[rom]
    ram = md.ram()
    vr = md.vram()
    r16 = lambda a: _ler16(ram, romb, a)
    s16 = lambda a: (lambda v: v - 0x10000 if v & 0x8000 else v)(r16(a))
    mapa = (r16(0xFFC77C) << 16 | r16(0xFFC77E))
    linhas = (r16(0xFFC78E) << 16 | r16(0xFFC790))
    defs = (r16(0xFFC75A) << 16 | r16(0xFFC75C))
    larg, alt = r16(0xFFC792), r16(0xFFC788)
    attr = r16(0xFFC796)
    sx, sy = s16(0xFFC73E), s16(0xFFC73C)
    ax, ay = s16(0xFFC72E), s16(0xFFC72C)
    erros = [0, 0, 0]
    total = 0
    for tx in range((sx - margem) >> 3, ((sx + 320 + margem + 7) >> 3)):
        lado = 0 if tx * 8 + 8 <= sx else (2 if tx * 8 >= sx + 320 else 1)
        if tx < 0 or (tx >> 2) >= larg:
            continue
        for ty in range(sy >> 3, (sy + 224 + 7) >> 3):
            if ty < 0 or (ty >> 2) >= alt:
                continue
            cell = r16(mapa + 2 * (r16(linhas + 2 * (ty >> 2)) + (tx >> 2)))
            if cell & 0x3800:
                continue
            c, r = tx & 3, ty & 3
            if cell & 0x200:
                c ^= 3
            if cell & 0x400:
                r ^= 3
            t = r16(defs + 2 * ((cell & 0x1FF) * 16 + r * 4 + c))
            fl = ((cell & 0x600) << 2) | (attr & 0xE000)
            if cell & 0x8000:
                fl ^= 0x8000
            esperado = ((t ^ fl) + (attr & 0x7FF)) & 0xFFFF
            col = ((tx * 8 + ax) >> 3) & 63
            lin = ((ty * 8 + ay) >> 3) & 31
            o = 0xE000 + (lin * 64 + col) * 2
            total += 1
            if (vr[o] << 8 | vr[o + 1]) != esperado:
                erros[lado] += 1
    return erros[0], erros[1], erros[2], total


def _s16(v):
    return v - 0x10000 if v & 0x8000 else v
