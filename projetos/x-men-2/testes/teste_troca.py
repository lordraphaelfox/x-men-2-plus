"""Passo 5: troca dinâmica de X-Men, pool compartilhado, sem vidas (patch/troca.asm).

Cada cenário confere uma regra da troca pela RAM (XP_* em $FFFE80, ver NOTAS "Troca dinâmica"):
- 1P: o PRESS START do original (canto inferior direito) não some depois da abertura nem depois do REMOVE 2P.
- 6 botões: Z abre a fileira e soltar troca; toque de START pausa (PAUSE na tabela de sprites).
- 3 botões: START segurado abre; toque curto ainda pausa.
- vida de cada X-Men guardada entre trocas e entre jogadores.
- "Troca sem espera" (8 regras), nos dois núcleos: regras (7 X-Men), elevador, agarrado, dois, regras3, queda.
- Buffer da troca (v0.18, "Buffer da troca e câmera agachado" item 1), nos dois núcleos: buffer (6 botões) e buffer3
  (3 botões): segurar guarda o pedido piscando, andando, no ar e atacando; abre quando libera; soltar cancela sem
  pausar; 2P um de cada vez; o pedido some na pausa, na morte e na troca de cena.
- 2P entra com START (escolhe, nasce perto do P1); nenhum X-Men nos dois; pausa 2P com REMOVE 2P.
- morte: quem morreu escolhe, reaparece no ponto seguro; todos mortos: a fase recomeça com o pool cheio.
- passar de fase restaura o pool e mantém o X-Men, sem tela de seleção; Magneto só com cena >= 18.
- DNA cheio revive quem morreu primeiro com $900; trocar com a bomba do Magneto no ar não trava.
Rodar: python teste_troca.py [ROM]. Sem argumentos extras roda todos os modos em processos separados (um MD
por processo); um só: python teste_troca.py ROM MODO (XM_PAD=3 e XT_WIDE=1 no ambiente). Sai 0 se passou.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

XP_VIDA, XP_ORDEM = 0xFFFE82, 0xFFFE90
XP_PARADO, XP_ENTRA = 0xFFFE98, 0xFFFE9A      # bytes (P1, P2)
XP_SEGURA, XP_PEND, XP_REINICIA = 0xFFFEA0, 0xFFFEA2, 0xFFFEA3
XP_ABERTA, XP_CURSOR, XP_QUEM, XP_TROCAS = 0xFFFEA5, 0xFFFEA6, 0xFFFEA7, 0xFFFEA8
XP_N, XP_LISTA, XP_MENU = 0xFFFEAB, 0xFFFEAC, 0xFFFEB3
SPR = 0xFFE226
P1, P2 = xm2.P1, xm2.P2
FALHAS = []


def conf(ok, msg):
    print(("ok    " if ok else "FALHA ") + msg)
    if not ok:
        FALHAS.append(msg)


def pool(md):
    return [md.r16(XP_VIDA + 2 * i) for i in range(7)]


def lista(md):
    return list(md.read(XP_LISTA, md.r8(XP_N)))


def sprites(md):
    """Entradas da tabela de sprites na cadeia de ligações (as soltas são restos de quadros velhos):
    [(y, tile, x)]."""
    t, i, out = md.read(SPR, 640), 0, []
    for _ in range(80):
        e = t[8 * i:8 * i + 8]
        out.append((e[0] << 8 | e[1], (e[4] << 8 | e[5]) & 0x7FF, e[6] << 8 | e[7]))
        i = e[3]
        if i == 0:
            break
    return out


def press_start(md, quadros=160):
    """Quadros com o PRESS START do original (tile $7D0, y 328: lugar do HUD do P2) aceso."""
    n = 0
    for _ in range(quadros):
        md.run(1)
        n += any(y == 328 and t == 0x7D0 for y, t, _ in sprites(md))
    return n


def press_minutos(md, minutos=3):
    """1P parado por alguns minutos (vida reposta; se morrer, escolhe o primeiro): o PRESS START do
    original continua piscando. No original ele some no fim da abertura da Sibéria."""
    for i in range(minutos * 3600 // 60):
        md.run(60)
        md.w16(P1 + xm2.O_VIDA, 0x700)
        if md.r8(XP_ABERTA) == 1:
            md.run(5)
            md.run(2, "B")
    return press_start(md)


def pausado(md):
    """O PAUSE do jogo usa os tiles $794/$798 nas entradas 0/1 da tabela de sprites."""
    return md.r16(SPR + 4) & 0x7FF == 0x794


def abrir_fileira(md, botao, max_q=60):
    for _ in range(max_q):
        md.run(1, botao)
        if md.r8(XP_ABERTA) == 1:
            return True
    return False


def trocar(md, botao, passos=1, lado="RIGHT"):
    """Abre a fileira, anda `passos` e solta. Devolve (X-Men escolhido, abriu?)."""
    if not abrir_fileira(md, botao):
        md.run(5)
        return None, False
    if botao.startswith("2:") and not lado.startswith("2:"):
        lado = "2:" + lado
    for _ in range(passos):
        md.run(2, botao, lado)
        md.run(2, botao)
    alvo = md.r8(XP_CURSOR)
    md.run(4)
    md.run(4)
    return alvo, True


def esperar_troca(md):
    """Os dois jogadores parados 0,5 s e sem piscar."""
    pronto = lambda i, p: md.r8(xm2.P1_CHAR + (xm2.P2_CHAR - xm2.P1_CHAR) * i) == 0xFF or (
        md.r8(XP_PARADO + i) == 30 and not 0 < md.r16(p + 0x6A) < 0x8000)
    md.run(20)
    md.run_until(lambda m: pronto(0, P1) and pronto(1, P2), 400)


def matar(md, p=P1):
    """Morte como a do XPlayer_TakeDamage com a vida em 0: o estado vira XPlayer_StartDeath ($1F0334)."""
    md.w16(p + xm2.O_VIDA, 0)
    md.write(p + 0x5C, (0x1F0334).to_bytes(4, "big"))
    md.w16(p + 0x6A, 40000)                 # como o jogo: sem isto outro golpe recomeça a morte
    for _ in range(400):
        md.run(1)
        if md.r8(XP_PEND) or md.r8(XP_REINICIA) or md.r8(XP_ABERTA):
            return True
    return False


def anda(md, quadros=60):
    q = md.r16(xm2.QUADRO_FASE)
    md.run(quadros, "RIGHT")
    return md.r16(xm2.QUADRO_FASE) - q


# ---------------------------------------------------------------------------
def modo6():
    md = xm2.abrir(None)
    xm2.entrar(md)
    md.run(200)
    c0 = md.r8(xm2.P1_CHAR)
    conf(md.r16(0xFFFE80) == 0x5850 and pool(md)[6] == 0x700, f"pool montado {pool(md)}")
    md.w8(0xFFC646, 0)                      # fim da abertura da Sibéria: no original o PRESS START some
    aceso = press_start(md)
    conf(md.r8(xm2.P2_CHAR) == 0xFF and 50 <= aceso <= 110,
         f"1P: PRESS START do original continua piscando depois da abertura ({aceso}/160)")

    aceso = press_minutos(md)
    conf(md.r8(xm2.P2_CHAR) == 0xFF and md.r8(0xFFC646) == 0 and 50 <= aceso <= 110,
         f"1P: PRESS START ainda na tela depois de 3 min ({aceso}/160)")
    c0 = md.r8(xm2.P1_CHAR)

    # toque de START pausa
    md.run(2, "START")
    md.run(10)
    conf(pausado(md) and md.r8(XP_ABERTA) == 0, "6 botões: toque de START pausa")
    md.run(2, "START")
    md.run(20)
    conf(not pausado(md) and anda(md, 30) >= 28, "pausa sai com START")

    # Z troca; vida guardada
    md.w16(P1 + xm2.O_VIDA, 0x480)
    esperar_troca(md)            # perder vida conta como dano
    alvo, abriu = trocar(md, "Z")
    l0 = lista(md)
    conf(abriu and md.r8(xm2.P1_CHAR) == alvo != c0, f"Z troca {xm2.NOME_XMEN[c0]} -> {alvo}")
    conf(pool(md)[c0] == 0x480, f"vida do X-Men de antes guardada {pool(md)[c0]:#x}")
    conf(xm2.vida(md) == pool(md)[alvo], f"vida do novo = pool {xm2.vida(md):#x}")
    conf(md.r32(P1) == xm2.CLASSE_XMEN[alvo], "classe do objeto trocada")
    conf(anda(md) >= 58, "laço anda depois da troca")

    # acabou de andar: um toque não troca antes de 0,5 s parado (segurar abriria ao liberar: buffer, modo "buffer")
    abriu = tenta(md)
    conf(not abriu and md.r8(xm2.P1_CHAR) == alvo, "não troca logo depois de andar")
    esperar_troca(md)
    c1 = md.r8(xm2.P1_CHAR)
    # volta ao de antes: a vida $480 continua lá
    if abrir_fileira(md, "Z"):
        for _ in range(7):
            if md.r8(XP_CURSOR) == c0:
                break
            md.run(2, "Z", "RIGHT")
            md.run(2, "Z")
        md.run(8)
    conf(md.r8(xm2.P1_CHAR) == c0 and xm2.vida(md) == 0x480, f"voltou ao {c0} com a vida $480 ({xm2.vida(md):#x})")
    esperar_troca(md)

    # 2P entra com START: fileira para ele, sem o X-Men do P1
    md.run(3, "2:START")
    for _ in range(10):
        md.run(1)
        if md.r8(XP_ABERTA):
            break
    l2 = lista(md)
    conf(md.r8(XP_QUEM) == 1 and c0 not in l2, f"2P: fileira do P2 sem o X-Men do P1 {l2}")
    md.run(5)
    md.run(2, "2:RIGHT")
    md.run(5)
    md.run(2, "2:START")
    md.run(150)
    c2 = md.r8(xm2.P2_CHAR)
    d = abs(xm2.pos(md)[0] - xm2.pos(md, P2)[0])
    conf(c2 <= 6 and c2 != c0 and md.r8(xm2.VIVOS) == 2, f"P2 entrou com {c2}, vivos {md.r8(xm2.VIVOS)}")
    conf(d < 100, f"P2 nasce perto do P1 ({d} px)")
    # P2 troca: a lista não tem o X-Men do P1
    esperar_troca(md)
    abrir_fileira(md, "2:Z")
    l2 = lista(md)
    conf(c0 not in l2 and c2 in l2, f"P2 troca: lista {l2} sem o {c0}")
    md.run(5)
    # vida entre jogadores: P2 machucado troca, P1 pega o X-Men dele
    esperar_troca(md)
    c2 = md.r8(xm2.P2_CHAR)
    md.w16(P2 + xm2.O_VIDA, 0x350)
    esperar_troca(md)
    a2, _ = trocar(md, "2:Z")
    esperar_troca(md)
    if abrir_fileira(md, "Z"):
        for _ in range(7):
            if md.r8(XP_CURSOR) == c2:
                break
            md.run(2, "Z", "RIGHT")
            md.run(2, "Z")
        md.run(8)
    conf(md.r8(xm2.P1_CHAR) == c2 and xm2.vida(md) == 0x350,
         f"P1 pega o {c2} que o P2 largou, com a vida dele ({xm2.vida(md):#x})")
    conf(md.r8(xm2.P1_CHAR) != md.r8(xm2.P2_CHAR), "nenhum X-Men nos dois jogadores")

    # pausa 2P: menu; CONTINUE volta; REMOVE 2P devolve o X-Men
    md.run(2, "START")
    md.run(8)
    conf(md.r8(XP_ABERTA) == 2 and md.r8(XP_MENU) == 0, "2P: START abre o menu CONTINUE/REMOVE 2P")
    md.run(2, "START")
    md.run(10)
    conf(md.r8(XP_ABERTA) == 0 and md.r8(xm2.VIVOS) == 2, "CONTINUE volta ao jogo com os dois")
    md.run(2, "START")
    md.run(8)
    md.run(2, "DOWN")
    md.run(4)
    md.run(2, "START")
    md.run(20)
    c2 = a2
    conf(md.r8(xm2.P2_CHAR) == 0xFF and md.r8(xm2.VIVOS) == 1, "REMOVE 2P tira o P2")
    conf(press_start(md) >= 50 and md.r16(0xFFFE80) == 0x5850, "PRESS START volta depois do REMOVE 2P")
    conf(anda(md) >= 58, "laço anda depois do REMOVE 2P")

    # morte com escolha
    esperar_troca(md)
    cm = md.r8(xm2.P1_CHAR)
    conf(matar(md), "P1 morre")
    for _ in range(200):
        md.run(1)
        if md.r8(XP_ABERTA):
            break
    lm = lista(md)
    conf(pool(md)[cm] == 0 and cm not in lm and md.r8(XP_ORDEM + cm) == 1, f"morto sai do pool {lm}")
    md.run(5)
    md.run(2, "B")
    md.run(120)
    conf(md.r8(xm2.P1_CHAR) in lm and md.r8(XP_PEND) == 0, f"escolheu {md.r8(xm2.P1_CHAR)} depois de morrer")
    x, y = xm2.pos(md)
    conf(x > 0 and y > 0 and anda(md) >= 58, f"reaparece no ponto seguro ({x}, {y}) e anda")

    # DNA cheio revive o primeiro morto (Sibéria: DNA em (4784, 776))
    md.w16(xm2.CENA_FIM, 0)
    xm2.teleporte(md, 4712, 560)
    md.w16(P1 + xm2.O_VIDA, 0x200)
    xm2.teleporte(md, 4784, 770, quadros=60)
    conf(pool(md)[cm] == 0x900 and md.r8(XP_ORDEM + cm) == 0 and xm2.vida(md) == 0x900,
         f"DNA cheio revive o {cm} com $900 (pool {pool(md)}, vida {xm2.vida(md):#x})")

    # todos mortos: a fase recomeça com o pool cheio, sem gastar nada
    c = md.r8(xm2.P1_CHAR)
    for i in range(7):
        if i != c:
            md.w16(XP_VIDA + 2 * i, 0)
    matar(md)
    conf(md.r8(XP_REINICIA) == 1, "todos mortos: reinício marcado")
    md.run_until(lambda m: m.r16(xm2.QUADRO_FASE) < 20, 2000)
    md.run_until(lambda m: m.r16(xm2.QUADRO_FASE) > 60, 2000)
    conf(md.r16(xm2.CENA) == 0 and pool(md) == [0x700] * 7 and xm2.vida(md) == 0x700,
         f"recomeça a Sibéria com todos ({pool(md)})")
    conf(anda(md) >= 58, "laço anda depois do reinício")

    # passar de fase: pool cheio, mesmo X-Men, sem seleção (cena 3 passa sozinha)
    c = md.r8(xm2.P1_CHAR)
    xm2.ir_para_cena(md, 2)
    md.w16(P1 + xm2.O_VIDA, 0x300)
    md.w16(XP_VIDA, 0) if c != 0 else None
    md.run(2)
    md.w16(xm2.CENA_FIM, 1)
    seq, f0, nova = [], md.frame, False
    for i in range(3000):
        md.run(1)
        cn = md.r16(xm2.CENA)
        if not seq or seq[-1][0] != cn:
            seq.append((cn, md.frame - f0))
        nova |= cn == 4 and md.r16(xm2.QUADRO_FASE) < 20   # sem a tela Cerebro o contador chega velho
        if nova and md.r16(xm2.QUADRO_FASE) > 30:
            break
    conf(press_start(md, 64) >= 20, "PRESS START também na fase 4")
    conf(md.r16(xm2.CENA) == 4 and md.r8(xm2.P1_CHAR) == c and pool(md) == [0x700] * 7,
         f"passou de fase: cenas {seq}, X-Men {md.r8(xm2.P1_CHAR)} == {c}, pool {pool(md)}")

    # Magneto: fora antes da cena 18, dentro depois; trocar com a bomba no ar
    md.run(200)
    abrir_fileira(md, "Z")
    conf(6 not in lista(md), f"cena 4: sem Magneto {lista(md)}")
    md.run(5)
    xm2.com_xmen(md, xm2.MAGNETO, 19)
    md.run(200)
    abrir_fileira(md, "Z")
    conf(6 in lista(md), f"cena 19: Magneto no pool {lista(md)}")
    md.run(5)
    esperar_troca(md)
    bomba = False
    for i in range(60):
        md.run(4, *(("A",) if i % 2 else ()))
        if md.r16(0xFFE7AC + 4) & 0x8000 or md.r16(0xFFE8AE + 4) & 0x8000:
            bomba = True
            break
    no_ar = lambda: bool(md.r16(0xFFE7AC + 4) & 0x8000 or md.r16(0xFFE8AE + 4) & 0x8000)
    for _ in range(300):                    # 0,5 s parado: a bomba ainda está no ar?
        if md.r8(XP_PARADO) == 30:
            break
        md.run(1)
    bomba = (bomba, no_ar())
    conf(trocar(md, "Z")[1], "Magneto parado depois de atacar: troca")
    md.run(10)
    ativos = md.r16(0xFFE7AC + 4) & 0x8000 or md.r16(0xFFE8AE + 4) & 0x8000
    conf(md.r8(xm2.P1_CHAR) != 6 and not ativos, f"troca com objeto do Magneto (no ar: {bomba}) limpa os dois")
    conf(anda(md, 120) >= 118, "laço anda depois de trocar com a bomba")


def modo3():
    md = xm2.abrir(None)
    xm2.entrar(md)
    md.run(200)
    c0 = md.r8(xm2.P1_CHAR)
    md.run(3, "START")
    md.run(10)
    conf(pausado(md) and md.r8(XP_ABERTA) == 0, "3 botões: toque de START pausa")
    md.run(2, "START")
    md.run(20)
    conf(not pausado(md), "3 botões: sai da pausa")
    alvo, abriu = trocar(md, "START")
    conf(abriu and md.r8(xm2.P1_CHAR) == alvo != c0, f"3 botões: START segurado troca {c0} -> {alvo}")
    conf(not pausado(md) and anda(md) >= 58, "soltar START depois da troca não pausa")


def modo_wide():
    md = xm2.abrir_wide(None)
    xm2.entrar(md)
    md.run(200)
    m = md.r16(xm2.WS_M)
    # PRESS START: 4 sprites a partir de X = 352 + margem
    xs = []
    for _ in range(64):
        md.run(1)
        xs += [x for y, t, x in sprites(md) if y == 328 and t == 0x7D0]
    conf(m == 40 and xs and min(xs) == 365 + m, f"Wide: PRESS START na borda da margem {m}, X {sorted(set(xs))}")
    aceso = press_minutos(md)
    conf(md.r8(xm2.P2_CHAR) == 0xFF and 50 <= aceso <= 110, f"Wide: PRESS START ainda na tela depois de 3 min ({aceso}/160)")
    md.run(200)
    c0 = md.r8(xm2.P1_CHAR)
    abrir_fileira(md, "Z")
    n = md.r8(XP_N)
    xs = sorted(x for y, t, x in sprites(md) if y == 140 and t < 0x7D0 and t >= 0x794 and t not in range(0x794, 0x79B))
    meio = (xs[0] + xs[-1] + 16) / 2 if xs else 0
    conf(n == 6 and abs(meio - 288) <= 2, f"Wide: {n} rostos centrados (meio {meio})")
    md.run(2, "Z", "RIGHT")
    md.run(8)
    conf(md.r8(xm2.P1_CHAR) != c0 and anda(md) >= 58, "Wide: troca e o laço anda")


# ---------------------------------------------------------------------------
# "Troca sem espera": os 8 itens
# ---------------------------------------------------------------------------
def abrir():
    return (xm2.abrir_wide if os.environ.get("XT_WIDE") == "1" else xm2.abrir)(None)


def tenta(md, p=0, tres=False):
    """Um pedido de troca que não escolhe ninguém: abriu a fileira? (fecha no mesmo X-Men)"""
    pre = "2:" if p else ""
    abriu = False
    for _ in range(26 if tres else 2):
        md.run(1, pre + ("START" if tres else "Z"))
        abriu |= md.r8(XP_ABERTA) == 1
    md.run(4)
    return abriu


def ar(md, p=P1):
    return md.r8(p + 4) & 0x10


def livres(md):
    return sum(md.r16(0xFFF118 + 0x16 * i) == 0xFFFD for i in range(30))


def zera(md, p=0):
    """Anda um quadro para cada lado e para: a liberação de quem entrou acaba."""
    pre = "2:" if p else ""
    md.run(1, pre + "LEFT")
    md.run(1)


def regras():
    md = abrir()
    xm2.entrar(md)
    for c in range(7):
        nome = xm2.NOME_XMEN[c]
        xm2.com_xmen(md, c, 25)         # SavageC1: chão liso, Magneto liberado
        md.run(100)
        ini = md.save_state()

        def de_novo():
            md.load_state(ini)

        conf(tenta(md), f"{nome}: começo de fase, sem agir: troca na hora (item 4)")
        # item 2: cada ação zera; libera 30 quadros depois de acabar, nem antes
        for acao, quadros in (("LEFT", 2), ("RIGHT", 20), ("B", 2), ("C", 3), ("A", 3), ("Y", 2)):
            de_novo()
            md.run(quadros, acao)
            zerou = md.r8(XP_PARADO) == 0
            for _ in range(300):
                if md.r8(XP_PARADO) == 1:
                    break
                md.run(1)
            md.run(20)
            cedo = tenta(md)
            n = md.r8(XP_PARADO)
            md.run(30 - n if n < 30 else 0)
            conf(zerou and not cedo and n < 30 and tenta(md),
                 f"{nome}: {acao} zera, cedo não abre ({n}/30), depois de 0,5 s parado abre")
        # carregar poder
        de_novo()
        md.run(60, "A")
        conf(md.r8(XP_PARADO) == 0, f"{nome}: segurando A não conta")
        # agachado e olhando para cima valem, e mudar de um para o outro não zera
        de_novo()
        zera(md)
        for lado in ("DOWN", "UP", "DOWN"):
            md.run(12, lado)
            md.run(3)
        n = md.r8(XP_PARADO)
        md.run(30 - min(n, 30), "DOWN")
        abriu = False
        for _ in range(3):
            md.run(1, "DOWN", "Z")
            abriu |= md.r8(XP_ABERTA) == 1
        md.run(4)
        conf(n >= 25 and abriu, f"{nome}: agachado e olhando para cima contam ({n}) e abrem")
        # item 3: piscando bloqueia, mas o tempo conta
        de_novo()
        zera(md)
        md.w16(P1 + 0x6A, 70)
        md.run(45)
        pisca, n = md.r16(P1 + 0x6A), md.r8(XP_PARADO)
        cedo = tenta(md)
        while 0 < md.r16(P1 + 0x6A) < 0x8000:
            md.run(1)
        conf(pisca > 0 and n == 30 and not cedo and tenta(md),
             f"{nome}: piscando ({pisca}) não abre, conta ({n}) e abre ao parar de piscar")
        # o golpe em si zera (aqui só a vida cai, sem sair do comando)
        de_novo()
        md.w16(P1 + xm2.O_VIDA, 0x600)
        md.run(1)
        conf(md.r8(XP_PARADO) == 0 and not tenta(md), f"{nome}: dano zera")
        # no ar não troca
        de_novo()
        md.run(6, "C")
        md.run(4)
        conf(ar(md) and not tenta(md), f"{nome}: no ar não abre")
        # buffer: apertou cedo e segurou: abre sozinho quando libera
        de_novo()
        zera(md)
        md.run(5)
        q = segura_ate_abrir(md, 60, "Z")
        conf(q is not None and 20 <= q <= 27 and not pausado(md), f"{nome}: apertou cedo e segurou: abre ao liberar ({q})")
        md.run(4)
        # trocou: troca de novo na hora, sem esperar (item 4)
        de_novo()
        md.run(2, "Z")
        alvo, abriu = trocar(md, "Z")
        conf(abriu and md.r8(xm2.P1_CHAR) == alvo != c, f"{nome}: troca para {alvo}")
        n = 0
        while not tenta(md) and n < 20:
            n += 1
        conf(n <= 2, f"{nome}: e de novo logo em seguida ({n} tentativas sem efeito, até pousar)")
        # trocou e atacou: perde a liberação
        md.run(2, "B")
        conf(md.r8(XP_PARADO) == 0 and not tenta(md), f"{nome}: trocou e atacou: volta a esperar")

    # Magneto voando (segundo C, seguro) não troca, por mais que fique parado
    xm2.com_xmen(md, xm2.MAGNETO, 25)
    md.run(100)
    md.run(8, "C")
    md.run(2)
    md.run(90, "C")
    voa = ar(md)
    t = 0
    for _ in range(4):
        md.run(1, "C", "Z")
        t += md.r8(XP_ABERTA)
        md.run(2, "C")
    conf(voa and t == 0 and md.r8(XP_PARADO) == 0, "Magneto voando parado no ar: não abre")

    # trocas em sequência: nada vaza
    xm2.com_xmen(md, 0, 25)
    md.run(200)
    antes, n0, objs = livres(md), md.r16(XP_TROCAS), len(xm2.objetos(md))
    q = 0
    for i in range(60):
        for _ in range(10):
            alvo, abriu = trocar(md, "Z", passos=1 + i % 3)
            if abriu:
                break
            q += 1
    feitas = md.r16(XP_TROCAS) - n0
    md.run(60)
    conf(feitas == 60 and livres(md) >= antes - 1 and len(xm2.objetos(md)) <= objs + 3 and anda(md) >= 58,
         f"60 trocas seguidas ({feitas}, {q} apertos sem efeito): timers livres {antes} -> {livres(md)}, "
         f"objetos {objs} -> {len(xm2.objetos(md))}, o laço anda")


def elevador():
    """SentinelsB1 começa num elevador que sobe: parado nele conta, e trocar nele não congela nem derruba."""
    md = abrir()
    xm2.entrar(md)
    xm2.ir_para_cena(md, 4)
    md.run(20)
    ini = md.save_state()
    y0 = xm2.pos(md)[1]
    zera(md)
    md.run(32)
    sobe, n = y0 - xm2.pos(md)[1], md.r8(XP_PARADO)
    conf(md.r8(P1 + 0x3A) != 0xFF and sobe > 20 and n == 30 and tenta(md),
         f"elevador subindo ({sobe} px): o tempo conta ({n}) e abre")
    md.load_state(ini)
    plat = md.r8(P1 + 0x3A)
    antes, n0, ruins = livres(md), md.r16(XP_TROCAS), 0
    ys = []
    for i in range(40):
        for _ in range(15):
            if trocar(md, "Z", passos=1 + i % 2)[1]:
                break
        else:
            ruins += 1
        ys.append(xm2.pos(md)[1])
        if not anda_parado(md):
            ruins += 100
            break
    md.run(40)
    conf(ruins == 0 and md.r16(XP_TROCAS) - n0 == 40 and md.r8(P1 + 0x3A) == plat and livres(md) >= antes - 1,
         f"40 trocas em cima do elevador ({md.r16(XP_TROCAS) - n0}): y {ys[0]} -> {ys[-1]}, ainda nele, timers "
         f"{antes} -> {livres(md)}")
    # plataforma andando para o lado: a velocidade dela não conta como andar
    obj = md.r32(md.r32(0xFFCD5A) + 4 * plat)
    md.run(60)
    zera(md)
    x0 = xm2.pos(md)[0]
    for _ in range(32):
        x = md.r32(obj + 8) + 0x80
        md.write(obj + 8, x.to_bytes(4, "big"))
        md.w16(obj + 0x16, 0x80)
        md.run(1)
    conf(md.r8(XP_PARADO) == 30, f"plataforma com velocidade em x: conta (x {x0} -> {xm2.pos(md)[0]})")


def anda_parado(md):
    q = md.r16(xm2.QUADRO_FASE)
    md.run(4)
    return md.r16(xm2.QUADRO_FASE) != q


def queda():
    """CloneA2 começa caindo: a queda não gasta a liberação; no ar não troca, pousou troca."""
    md = abrir()
    xm2.entrar(md)
    xm2.ir_para_cena(md, 41)
    md.run(60)
    conf(ar(md) and not tenta(md) and md.r8(XP_ENTRA) == 1, "CloneA2: caindo não abre, e não perde a liberação")
    for _ in range(1500):
        if not ar(md) and md.r32(P1 + 0x94):
            break
        md.w16(P1 + 0x6A, 2)            # invencível na queda (o golpe gastaria a liberação, e é o certo)
        md.run(1)
    md.w16(P1 + 0x6A, 0)
    n = 0
    while not tenta(md) and n < 30:
        n += 1
    conf(n <= 4, f"CloneA2: pousou, troca ({n} tentativas, {n * 6} quadros)")


def fila_y(md):
    """(y na tela dos rostos, última linha das barras, 1ª linha dos rostos) da fileira aberta."""
    n = md.r8(XP_N)
    t = md.read(SPR, 8 * 3 * n)
    ys = [(t[8 * i] << 8 | t[8 * i + 1]) - 128 for i in range(3 * n)]
    return min(ys), max(ys) + 4


def por_linha(md):
    """Maior número de sprites e de pixels numa linha, só da fileira (limite H40: 20 e 320)."""
    n = 3 * md.r8(XP_N) + 4
    t = md.read(SPR, 8 * n)
    linhas = {}
    for i in range(n):
        y, tam = t[8 * i] << 8 | t[8 * i + 1], t[8 * i + 2]
        for k in range(8 * ((tam & 3) + 1)):
            a, b = linhas.get(y + k, (0, 0))
            linhas[y + k] = (a + 1, b + 8 * ((tam >> 2) + 1))
    return max(v[0] for v in linhas.values()), max(v[1] for v in linhas.values())


def espera_aberta(md, quadros=200):
    for _ in range(quadros):
        if md.r8(XP_ABERTA) == 1:
            md.run(1)
            return True
        md.run(1)
    return False


def dois():
    md = abrir()
    xm2.entrar(md)
    xm2.com_xmen(md, xm2.WOLVERINE, 25)         # SavageC1: ninguém ataca no começo
    md.run(100)
    EMCIMA, EMBAIXO = (12, 34), (189, 211)      # 12 px de borda dos dois lados (224 linhas)
    # entrada do 2P no meio da fase: embaixo, e não briga com o PRESS START
    md.run(3, "2:START")
    espera_aberta(md)
    y = fila_y(md)
    ps = [x for yy, t, x in sprites(md) if yy == 328 and 0x7D0 <= t <= 0x7D9]
    fim = max(x for yy, t, x in sprites(md)[:3 * md.r8(XP_N) + 4]) + 16
    conf(md.r8(XP_QUEM) == 1 and y == EMBAIXO, f"2P entra: fileira embaixo {y}")
    conf(not ps or min(ps) >= fim, f"e não encosta no PRESS START (fileira até {fim}, ele em {ps})")
    conf(por_linha(md)[0] <= 20 and por_linha(md)[1] <= 320, f"sprites e pixels por linha {por_linha(md)}")
    md.run(5)
    md.run(2, "2:B")
    md.run(1)
    n = 0
    while not tenta(md, 1) and n < 60:
        n += 1
    conf(n < 25 and md.r16(P2 + 0x6A) in (0, 0xFFFF), f"2P que entrou troca assim que pousa e para de piscar ({n * 6} quadros)")
    abrir_fileira(md, "2:Z")
    md.run(1, "2:Z")
    conf(fila_y(md) == EMBAIXO and md.r8(XP_QUEM) == 1, f"2P troca: fileira embaixo {fila_y(md)}")
    md.run(6)
    abrir_fileira(md, "Z")
    md.run(1, "Z")
    conf(fila_y(md) == EMCIMA and md.r8(XP_QUEM) == 0, f"1P troca: fileira em cima {fila_y(md)}")
    md.run(6)
    md.run(60)

    # item 6: só quem troca precisa estar parado
    base = md.save_state()
    for quem, outro in ((0, 1), (1, 0)):
        md.load_state(base)
        pre, po = ("", "2:")[quem], ("", "2:")[outro]
        md.run(20, po + "LEFT")
        t, cheio = 0, 0
        for _ in range(3):
            md.run(1, po + "LEFT", pre + "Z")
            t += md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == quem
            cheio |= md.r8(XP_PARADO + outro)
        conf(t and cheio == 0, f"P{quem + 1} troca com o parceiro andando, e o parceiro continua sem poder")

    # os dois juntos: P1 primeiro; depois o P2, se ainda segura
    md.load_state(base)
    md.run(3, "Z", "2:Z")
    um = md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == 0
    md.run(6, "Z", "2:Z")
    md.run(1, "2:Z")
    md.run(5, "2:Z")
    conf(um and md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == 1, "os dois juntos: P1, e depois o P2 que ainda segura")
    md.run(2, "2:Z", "2:RIGHT")
    md.run(2, "2:Z")
    a2 = md.r8(XP_CURSOR)
    md.run(6)
    conf(md.r8(xm2.P2_CHAR) == a2 and md.r8(XP_ABERTA) == 0, "e a escolha do P2 vale")
    md.load_state(base)
    md.run(3, "Z", "2:Z")
    md.run(6, "Z")
    md.run(10)
    conf(md.r8(XP_ABERTA) == 0, "os dois juntos, e o P2 soltou antes: só o P1")
    md.load_state(base)                 # o P2 sem estar liberado não entra na vez
    md.run(1, "2:LEFT")
    md.run(3)
    md.run(3, "Z", "2:Z")
    md.run(6, "Z", "2:Z")
    md.run(8, "2:Z")
    conf(md.r8(XP_ABERTA) == 0, "os dois juntos, o P2 tinha acabado de andar: só o P1")

    # depois de morrer: cada um no seu lugar, sem esperar (item 8), com o parceiro andando
    for p, lugar, pre in ((P1, EMCIMA, ""), (P2, EMBAIXO, "2:")):
        md.load_state(base)
        matar(md, p)
        ab = espera_aberta(md)
        conf(ab and fila_y(md) == lugar and md.r8(XP_QUEM) == (p == P2), f"depois de morrer: fileira {fila_y(md)}")
        md.run(5)
        md.run(2, pre + "A")
        c = md.r8(xm2.P2_CHAR if p == P2 else xm2.P1_CHAR)
        md.run(10)
        cedo = tenta(md, p == P2)
        n = 0
        while md.r16(p + 0x6A) not in (0, 0xFFFF) and n < 300:
            md.run(1)
            n += 1
        md.run(1)
        conf(c <= 6 and not cedo and n and tenta(md, p == P2),
             f"voltou com {c}: piscando não troca; parou de piscar ({n}), troca na hora")


def regras3():
    md = abrir()
    xm2.entrar(md)
    xm2.com_xmen(md, xm2.WOLVERINE, 25)
    md.run(200)
    ini = md.save_state()
    zera(md)
    t = 0
    for _ in range(26):                 # START seguro com o tempo correndo: libera só no 30º
        md.run(1, "START")
        t += md.r8(XP_ABERTA)
    md.run(10)
    conf(t == 0 and not pausado(md), "3 botões: START seguro sem liberação não abre nem pausa ao soltar")
    md.run(20)
    conf(tenta(md, tres=True), "3 botões: segurando de novo, abre")
    md.load_state(ini)
    zera(md)
    md.run(3, "START")
    md.run(10)
    conf(pausado(md), "3 botões: toque rápido sem liberação pausa")
    md.run(2, "START")
    md.run(20)
    # 2P com os dois segurando START
    md.load_state(ini)
    md.run(3, "2:START")
    espera_aberta(md)
    md.run(5)
    md.run(2, "2:B")
    md.run(150)
    base = md.save_state()
    md.run(24, "START", "2:START")
    um = md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == 0
    md.run(26, "2:START")
    conf(um and md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == 1, "3 botões: os dois juntos: P1, depois o P2")
    md.run(10)
    md.load_state(base)
    md.run(24, "START", "2:START")
    md.run(5, "START")
    md.run(30)
    conf(md.r8(XP_ABERTA) == 0, "3 botões: o P2 soltou com a fileira do P1 aberta: nem troca nem pausa")


LIB = {}


def segura_ate_abrir(md, quadros, *botoes, p=0):
    """Segura os botões até a fileira abrir: devolve em que quadro abriu (0 = no primeiro) ou None.
    LIB[p] = primeiro quadro em que o jogador p estava liberado (0,5 s parado e sem piscar), ou None."""
    obj = (P1, P2)[p]
    LIB[p] = None
    for i in range(quadros):
        md.run(1, *botoes)
        if LIB[p] is None and md.r8(XP_PARADO + p) == 30 and not 0 < md.r16(obj + 0x6A) < 0x8000:
            LIB[p] = i                  # a troca abre na mesma passada em que libera
        if md.r8(XP_ABERTA) == 1:
            return i
    return None


def vez_do_p2(md, quadros, *botoes):
    """O P1 soltou o botão com a fileira dele aberta: espera a dele fechar e a do P2 abrir (pode ser na passada
    seguinte). Devolve em quantos quadros a do P2 abriu, ou None."""
    for i in range(quadros):
        md.run(1, *botoes)
        if md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == 1:
            return i
    return None


def na_hora(q, p=0):
    """Abriu no quadro em que liberou (ou no seguinte)."""
    return q is not None and LIB[p] is not None and 0 <= q - LIB[p] <= 1


def fecha(md, pre=""):
    """Fileira aberta pelo buffer: solta e espera fechar (fica no mesmo X-Men)."""
    md.run(6)
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60)
    md.run(2)


def buffer():
    """6 botões (Z): o pedido guardado enquanto o Z está seguro."""
    md = abrir()
    xm2.entrar(md)
    xm2.com_xmen(md, xm2.WOLVERINE, 25)         # SavageC1: ninguém ataca no começo
    md.run(200)
    ini = md.save_state()
    # piscando: abre logo que para de piscar (o tempo contou durante as piscadas)
    zera(md)
    md.w16(P1 + 0x6A, 70)
    q = segura_ate_abrir(md, 120, "Z")
    pisca = md.r16(P1 + 0x6A)
    conf(na_hora(q) and q >= 60 and pisca in (0, 0xFFFF), f"buffer: piscando, abre ao parar de piscar ({q}, liberou {LIB[0]})")
    fecha(md)
    # andando: abre 0,5 s depois de parar, ainda com o Z seguro
    md.load_state(ini)
    md.run(20, "RIGHT", "Z")
    a = md.r8(XP_ABERTA)
    q = segura_ate_abrir(md, 120, "Z")
    conf(not a and na_hora(q) and q >= 30, f"buffer: andando com Z, abre quando libera, 0,5 s depois de parar ({q})")
    fecha(md)
    # no ar (pulo): abre 0,5 s depois de pousar
    md.load_state(ini)
    md.run(6, "C", "Z")
    no_ar, a, q0 = ar(md), md.r8(XP_ABERTA), md.frame
    md.run_until(lambda m: not ar(m), 120, "Z")
    pousou = md.frame - q0
    q = segura_ate_abrir(md, 120, "Z")
    conf(no_ar and not a and na_hora(q) and q >= 30,
         f"buffer: pulou com Z, pousou em {pousou} quadros e abriu {q} depois, quando liberou")
    fecha(md)
    # atacando: cada golpe zera; abre 0,5 s depois do último
    md.load_state(ini)
    zera(md)
    md.run(15, "Z")
    for _ in range(3):
        md.run(2, "Z", "B")
        md.run(14, "Z")
    a = md.r8(XP_ABERTA)
    q = segura_ate_abrir(md, 120, "Z")
    conf(not a and na_hora(q) and q >= 10, f"buffer: atacando com Z seguro, abre 0,5 s depois do último golpe ({q})")
    fecha(md)
    # soltar cancela, sem pausar; apertar de novo já liberado abre na hora
    md.load_state(ini)
    md.run(20, "RIGHT", "Z")
    md.run(10, "Z")
    md.run(60)
    q = md.r16(xm2.QUADRO_FASE)
    md.run(4)
    conf(md.r8(XP_ABERTA) == 0 and md.r8(XP_SEGURA) == 0 and not pausado(md) and md.r16(xm2.QUADRO_FASE) != q,
         "buffer: soltou antes de liberar: cancela, sem pausar")
    md.run_until(lambda m: m.r8(XP_PARADO) == 30 and not 0 < m.r16(P1 + 0x6A) < 0x8000, 400)
    md.run(2)
    q = segura_ate_abrir(md, 3, "Z")
    conf(q is not None and q <= 1, f"buffer: apertou de novo já liberado: abre na hora ({q})")
    fecha(md)
    # o Z seguro desde antes de apertar não conta: precisa de um aperto (segurar a partir da pausa não pede)
    md.load_state(ini)
    md.run(10, "RIGHT", "Z")
    md.run(2, "Z", "START")
    md.run(10, "Z")
    pa = pausado(md)
    md.run(2, "Z", "START")
    md.run(10, "Z")
    q = segura_ate_abrir(md, 80, "Z")
    conf(pa and q is None and md.r8(XP_SEGURA) == 0, f"buffer: o pedido some na pausa (Z seguro depois dela: {q})")
    md.run(4)
    # morte: o pedido some; quem volta liberado não abre com o Z que já estava seguro
    md.load_state(ini)
    md.run(10, "RIGHT", "Z")
    md.run(1, "Z")
    seg = md.r8(XP_SEGURA)
    md.w16(P1 + xm2.O_VIDA, 0)
    md.write(P1 + 0x5C, (0x1F0334).to_bytes(4, "big"))
    md.w16(P1 + 0x6A, 40000)
    md.run_until(lambda m: m.r8(XP_ABERTA) == 1, 400, "Z")
    md.run(5, "Z")
    md.run(2, "Z", "A")
    md.run(10, "Z")
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60, "Z")
    md.run_until(lambda m: m.r16(P1 + 0x6A) in (0, 0xFFFF), 400, "Z")
    q = segura_ate_abrir(md, 60, "Z")
    conf(seg == 1 and q is None, f"buffer: o pedido some na morte (voltou liberado com o Z seguro: {q})")
    md.run(4)
    # troca de cena: o pedido não passa para a cena seguinte (que começa liberada)
    md.load_state(ini)
    md.run(10, "RIGHT", "Z")
    md.run(1, "Z")
    seg = md.r8(XP_SEGURA)
    md.w16(xm2.CENA, 24)                # recomeça a SavageC1 (cena 25)
    md.w8(xm2.CENA_FIXADA, 0)
    md.w16(xm2.CENA_FIM, 1)
    md.run_until(lambda m: m.r16(xm2.CENA) == 25 and m.r16(xm2.QUADRO_FASE) < 20, 4000, "Z")
    md.run_until(lambda m: m.r16(xm2.QUADRO_FASE) > 30, 4000, "Z")
    q = segura_ate_abrir(md, 60, "Z")
    conf(seg == 1 and q is None, f"buffer: o pedido some na troca de cena (Z seguro na cena nova: {q})")
    md.run(2)
    q = segura_ate_abrir(md, 3, "Z")
    conf(q is not None and q <= 1, f"buffer: na cena nova, um aperto abre na hora ({q})")
    fecha(md)

    # 2P
    md.load_state(ini)
    md.run(3, "2:START")
    espera_aberta(md)
    md.run(5)
    md.run(2, "2:B")
    md.run(150)
    base = md.save_state()
    # os dois andando e segurando: param juntos; abre o P1, depois o P2 que ainda segura
    md.run(1, "RIGHT", "2:LEFT", "Z", "2:Z")     # um passo dos dois: liberam na mesma passada
    a = md.r8(XP_ABERTA)
    q = segura_ate_abrir(md, 120, "Z", "2:Z")
    um = md.r8(XP_QUEM) == 0
    md.run(6, "2:Z")
    q2 = vez_do_p2(md, 30, "2:Z")
    conf(not a and q is not None and um and q2 is not None and md.r8(XP_QUEM) == 1,
         f"buffer 2P: os dois segurando andando: P1 abre ({q}), depois o P2 ({q2})")
    fecha(md)
    # o P2 soltou durante a fileira do P1: só o P1
    md.load_state(base)
    md.run(20, "RIGHT", "2:LEFT", "Z", "2:Z")
    segura_ate_abrir(md, 120, "Z", "2:Z")
    md.run(6)
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60)
    q2 = segura_ate_abrir(md, 60)
    conf(q2 is None and md.r8(XP_SEGURA + 1) == 0, "buffer 2P: o P2 soltou com a fileira do P1 aberta: cancela")
    # o P2 começa a segurar com a fileira do P1 aberta, sem estar liberado: abre quando libera
    md.load_state(base)
    md.run(20, "2:LEFT")
    md.run(1, "2:LEFT", "Z")
    md.run(2, "Z")
    a = md.r8(XP_ABERTA) == 1 and md.r8(XP_QUEM) == 0
    md.run(3, "Z", "2:Z")
    md.run(6, "2:Z")
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60, "2:Z")
    lib = md.r8(XP_PARADO + 1)
    q2 = segura_ate_abrir(md, 120, "2:Z", p=1)
    conf(a and lib < 30 and na_hora(q2, 1) and md.r8(XP_QUEM) == 1,
         f"buffer 2P: P2 segura durante a fileira do P1 ({lib}/30 ao fechar) e abre quando libera ({q2})")
    fecha(md)
    # o P1 piscando e o P2 liberado, os dois segurando: o P2 abre antes
    md.load_state(base)
    md.w16(P1 + 0x6A, 60)
    q2 = segura_ate_abrir(md, 6, "Z", "2:Z")
    quem = md.r8(XP_QUEM)
    md.run(6, "Z")
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60, "Z")
    q = segura_ate_abrir(md, 120, "Z")
    conf(q2 is not None and quem == 1 and na_hora(q) and md.r8(XP_QUEM) == 0,
         f"buffer 2P: P1 piscando, P2 abre ({q2}); o P1 abre quando para de piscar ({q})")
    fecha(md)


def buffer3():
    """3 botões: START segurado (20 quadros) guarda o pedido; o toque rápido pausa."""
    md = abrir()
    xm2.entrar(md)
    xm2.com_xmen(md, xm2.WOLVERINE, 25)
    md.run(200)
    ini = md.save_state()
    # andando com START: abre 0,5 s depois de parar, ainda seguro; soltar depois não pausa
    md.run(20, "RIGHT", "START")
    a = md.r8(XP_ABERTA)
    q = segura_ate_abrir(md, 120, "START")
    md.run(6)
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60)
    md.run(10)
    conf(not a and na_hora(q) and q >= 30 and not pausado(md),
         f"3 botões: andando com START, abre 0,5 s depois de parar ({q}) e não pausa")
    # piscando: abre ao parar de piscar
    md.load_state(ini)
    zera(md)
    md.w16(P1 + 0x6A, 70)
    q = segura_ate_abrir(md, 120, "START")
    conf(na_hora(q) and q >= 60, f"3 botões: piscando com START, abre ao parar de piscar ({q})")
    md.run(6)
    # pulando com START
    md.load_state(ini)
    md.run(6, "C", "START")
    md.run_until(lambda m: not ar(m), 120, "START")
    q = segura_ate_abrir(md, 120, "START")
    conf(na_hora(q) and q >= 30, f"3 botões: pulou com START, abre 0,5 s depois de pousar ({q})")
    md.run(6)
    # soltar antes cancela, sem pausar; toque rápido ainda pausa
    md.load_state(ini)
    md.run(20, "RIGHT", "START")
    md.run(8, "START")
    md.run(60)
    conf(md.r8(XP_ABERTA) == 0 and not pausado(md), "3 botões: soltou antes de liberar: cancela, sem pausar")
    md.run(3, "START")
    md.run(10)
    conf(pausado(md), "3 botões: toque rápido pausa")
    md.run(2, "START")
    md.run(20)
    # 2P: os dois segurando START andando
    md.load_state(ini)
    md.run(3, "2:START")
    espera_aberta(md)
    md.run(5)
    md.run(2, "2:B")
    md.run(150)
    base = md.save_state()
    md.run(1, "RIGHT", "2:LEFT", "START", "2:START")
    a = md.r8(XP_ABERTA)
    q = segura_ate_abrir(md, 120, "START", "2:START")
    um = md.r8(XP_QUEM) == 0
    md.run(6, "2:START")
    q2 = vez_do_p2(md, 30, "2:START")
    conf(not a and q is not None and um and q2 is not None and md.r8(XP_QUEM) == 1,
         f"3 botões 2P: os dois segurando START: P1 ({q}), depois o P2 ({q2})")
    md.run(6)
    md.run_until(lambda m: m.r8(XP_ABERTA) == 0, 60)
    md.run(10)
    conf(not pausado(md) and md.r8(XP_ABERTA) == 0, "3 botões 2P: soltar depois não pausa")
    # o pedido do P2 some quando o P1 pausa
    md.load_state(base)
    md.run(30, "2:LEFT", "2:START")
    seg = md.r8(XP_SEGURA + 1)
    md.run(3, "START", "2:START")
    md.run(10, "2:START")
    pa = md.r8(XP_ABERTA) == 2
    md.run(2, "START", "2:START")
    md.run(10, "2:START")
    q2 = segura_ate_abrir(md, 60, "2:START")
    conf(seg >= 20 and pa and q2 is None, f"3 botões 2P: o pedido do P2 some na pausa do P1 (pedido {seg}, depois {q2})")


def agarrado():
    """Escalando: o Wolverine no Wolverine_StateGrab do jogo ($197116, que liga +6 $2000), e o Beast e a Psylocke
    no instante em que se agarram sozinhos à parede da SpaceA1."""
    md = abrir()
    xm2.entrar(md)
    xm2.com_xmen(md, xm2.WOLVERINE, 25)
    md.run(100)
    md.write(P1 + 0xC0, b"\0\0")
    md.write(P1 + 0x5C, (0x197116).to_bytes(4, "big"))
    conta = abriu = preso = 0
    for i in range(92):
        md.run(1, *(("Z",) if i % 8 == 4 else ()))
        if i >= 2:
            conta, abriu = max(conta, md.r8(XP_PARADO)), abriu | md.r8(XP_ABERTA)
            preso += md.r8(P1 + 6) >> 5 & 1
    conf(preso == 90 and not abriu and conta == 0,
         f"Wolverine agarrado ({preso}/90 quadros): não conta ({conta}) nem abre")
    for c in (xm2.BEAST, xm2.PSYLOCKE):
        xm2.com_xmen(md, c, 37)
        for i in range(950):
            md.w16(P1 + 0x6A, 2)                # os inimigos dali não acertam
            anda_la = i >= 150 and not md.r16(P1 + 4) & 0x100 and xm2.pos(md)[0] <= 400
            md.run(1, *(("RIGHT",) if anda_la else ("RIGHT", "C") if i >= 400 and i % 60 < 45 else ()))
            if md.r16(P1 + 0xC0) & 3:
                break
        preso, abriu = md.r16(P1 + 0xC0) & 3, 0
        md.run(1)
        md.w16(P1 + 0x6A, 0)
        for _ in range(2):
            md.run(1, "Z")
            abriu |= md.r8(XP_ABERTA)
        conf(preso and md.r16(P1 + 0xC0) & 3 and not abriu and md.r8(XP_PARADO) == 0,
             f"{xm2.NOME_XMEN[c]} na parede (modo {preso}): não abre")


def main():
    modo = sys.argv[2] if len(sys.argv) > 2 else None
    if modo is None:
        rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
        casos = [("6", "6", "0"), ("3", "3", "0"), ("wide", "6", "0")]
        casos += [(m, "3" if m in ("regras3", "buffer3") else "6", w)
                  for m in ("regras", "buffer", "buffer3", "elevador", "queda", "agarrado", "dois", "regras3")
                  for w in ("0", "1")]

        def roda(c):
            env = dict(os.environ, XM_PAD=c[1], XT_WIDE=c[2], PYTHONIOENCODING="utf-8")
            return c, subprocess.run([sys.executable, __file__, rom, c[0]], env=env, capture_output=True,
                                     text=True, encoding="utf-8")
        ruins = 0
        with ThreadPoolExecutor(4) as ex:
            for c, r in ex.map(roda, casos):
                print(f"--- {c[0]}{' Wide' if c[2] == '1' else ''}")
                print(r.stdout.rstrip() + ("\n" + r.stderr[-1500:] if r.returncode else ""))
                ruins += r.returncode != 0
        sys.exit(1 if ruins else 0)
    try:
        {"6": modo6, "3": modo3, "wide": modo_wide, "regras": regras, "elevador": elevador, "queda": queda, "agarrado": agarrado,
         "dois": dois, "regras3": regras3, "buffer": buffer, "buffer3": buffer3}[modo]()
    except (AssertionError, TimeoutError) as e:
        FALHAS.append(str(e))
        print(f"FALHOU: {e}")
    if FALHAS:
        print(f"FALHOU ({modo}): {len(FALHAS)} item(ns)")
        sys.exit(1)
    print(f"OK ({modo})")


if __name__ == "__main__":
    main()
