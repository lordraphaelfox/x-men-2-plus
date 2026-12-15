"""Gera patch/raio_cyclops.inc: os registros do raio do Cyclops com as listas de peças
estendidas até RAIO_ALCANCE px (lido do main.asm). Rodar de novo se mudar RAIO_ALCANCE:
    python projetos\\x-men-2\\patch\\gerar_raio.py

Formato (xmen2disasm, Cyclops_StartBeam/Cyclops_DrawBeam): o "registro do raio" de cada direção
(ponteiro na tabela de saltos, $200 + jt + 2) tem 3 words: deslocamento do registro de cada nível
(força 1/2/4). Registro de nível: +0/+1 origem x/y (bytes), +2/+4 deslocamento das listas A e B,
+6/+7 quantas peças em cada (byte com sinal), +8 ?, +9 tipo do ataque, +$A/+$B ?, +$C direção,
+$D comprimento da sonda (byte). Peça (8 bytes): word x, word y, byte (bits 0-2 grupo, 3-4
espelhos), byte tamanho, word tile.

Estender: a lista é uma fila de grupos (peças com o mesmo grupo ficam no mesmo ponto do raio).
O último grupo é a ponta; o penúltimo é o "meio". Copiamos o meio, deslocado pelo passo entre o
antepenúltimo e o penúltimo, até o raio cobrir RAIO_ALCANCE; a ponta vai para o fim. Nos
registros novos o byte +$D vale $FF e o comprimento da sonda vem na word +$E (o gancho
SondaRaio do main.asm lê assim). O passo das cópias fica só no eixo da direção (reto: só x;
vertical: só y), senão a inclinação do original se acumula e o raio sai em degrau.
"""
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
ROM = RAIZ / "roms" / "X-Men 2 - Clone Wars (USA, Europe).bin"
JT = [0x4A4A, 0x4A52, 0x4A5A, 0x4A62, 0x4A6A, 0x4A72, 0x4A7A, 0x4A82, 0x4A8A, 0x4A92, 0x4A9A]


def alcance():
    m = re.search(r"^RAIO_ALCANCE\s+equ\s+(\d+)", (AQUI / "main.asm").read_text(encoding="utf-8"), re.M)
    return int(m.group(1))


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s8(v):
    return v - 0x100 if v & 0x80 else v


def ler_lista(d, p, n):
    return [(s16(int.from_bytes(d[p + 8 * i:p + 8 * i + 2], "big")),
             s16(int.from_bytes(d[p + 8 * i + 2:p + 8 * i + 4], "big")),
             d[p + 8 * i + 4], d[p + 8 * i + 5],
             int.from_bytes(d[p + 8 * i + 6:p + 8 * i + 8], "big")) for i in range(n)]


def estender(pecas, direcao, org, alc):
    if not pecas:
        return pecas
    grupos = []
    for pc in pecas:
        if grupos and (grupos[-1][0][2] & 7) == (pc[2] & 7):
            grupos[-1].append(pc)
        else:
            grupos.append([pc])
    if len(grupos) < 3:
        return pecas
    meio, ponta = grupos[-2], grupos[-1]
    dx, dy = meio[0][0] - grupos[-3][0][0], meio[0][1] - grupos[-3][0][1]
    # O passo vai só no eixo do raio. Nos níveis 1 e 2 o original alarga o raio até a ponta, e o
    # passo entre os grupos tem um pouco de y (reto) ou de x (vertical): repetido, isso subia em
    # degrau a cada cópia (bug da v0.2, raio torto no aparelho de teste). As diagonais já andam em 45 graus.
    if direcao == 0:
        dy = 0
    elif direcao in (1, 2):
        dx = 0
    if dx == 0 and dy == 0:
        return pecas

    def chega(pcs):     # quanto o raio cobre, a partir da origem, no eixo da direção
        if direcao == 0:
            return max(abs(p[0]) for p in pcs)
        if direcao in (1, 2):
            return max(abs(p[1]) for p in pcs)
        return max(max(abs(p[0]), abs(p[1])) for p in pcs)

    k, novos = 0, []
    while chega([p for g in grupos[:-1] + novos for p in g]) < alc:
        k += 1
        g_id = ((meio[0][2] & 7) + k) & 7
        novos.append([(x + k * dx, y + k * dy, (b4 & ~7) | g_id, tam, tile) for (x, y, b4, tam, tile) in meio])
    g_ponta = ((meio[0][2] & 7) + k + 1) & 7
    ponta = [(x + k * dx, y + k * dy, (b4 & ~7) | g_ponta, tam, tile) for (x, y, b4, tam, tile) in ponta]
    out = [p for g in grupos[:-1] for p in g] + [p for g in novos for p in g] + ponta
    assert len(out) < 128, "peças demais para o contador (byte com sinal)"
    return out


def main():
    d = ROM.read_bytes()
    alc = alcance()
    linhas = [f"; Gerado por gerar_raio.py (RAIO_ALCANCE = {alc}); não editar à mão.", ""]
    for jt in JT:
        rec = int.from_bytes(d[0x200 + jt + 2:0x200 + jt + 6], "big")
        nome = f"Raio_{jt:04X}"
        linhas.append(f"{nome}:\t\t\t; original ${rec:06X} (tabela de saltos ${jt:04X})")
        linhas.append(f"        dc.w    {nome}_0-{nome}, {nome}_1-{nome}, {nome}_2-{nome}")
        for lv in range(3):
            r = rec + s16(int.from_bytes(d[rec + 2 * lv:rec + 2 * lv + 2], "big"))
            cab = d[r:r + 14]
            direcao = cab[12]
            org = (s8(cab[0]), s8(cab[1]))
            la = ler_lista(d, r + s16(int.from_bytes(cab[2:4], "big")), cab[6])
            lb = ler_lista(d, r + s16(int.from_bytes(cab[4:6], "big")), cab[7])
            la, lb = estender(la, direcao, org, alc), estender(lb, direcao, org, alc)
            n = f"{nome}_{lv}"
            linhas.append(f"{n}:")
            linhas.append(f"        dc.b    ${cab[0]:02X}, ${cab[1]:02X}")
            linhas.append(f"        dc.w    {n}_A-{n}, {n}_B-{n}")
            linhas.append(f"        dc.b    {len(la)}, {len(lb)}, ${cab[8]:02X}, ${cab[9]:02X}, ${cab[10]:02X}, ${cab[11]:02X}, {direcao}, $FF")
            linhas.append(f"        dc.w    RAIO_ALCANCE    ; comprimento da sonda (original {cab[13]})")
            for rot, lst in (("A", la), ("B", lb)):
                linhas.append(f"{n}_{rot}:")
                for (x, y, b4, tam, tile) in lst:
                    linhas.append(f"        dc.w    {x}, {y}")
                    linhas.append(f"        dc.b    ${b4:02X}, ${tam:02X}")
                    linhas.append(f"        dc.w    ${tile:04X}")
        linhas.append("")
    (AQUI / "raio_cyclops.inc").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("raio_cyclops.inc gerado")


if __name__ == "__main__":
    main()
