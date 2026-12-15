"""Passo 2: clone de Magneto (chefe secreto, CloneA5) alcançado só atravessando a parede do
3º andar, sem quebrar a parede, acertar o ponto nem matar o próprio clone.
Rodar: python teste_clone.py [ROM]. Sai 0 se passou, 1 se falhou.
Mede a ROM dada e a original (segundo processo, `--medir`): na original o jogador para na
parede (x ~2855) e o EVILMAGNETO não nasce; no mod ele passa e o clone nasce e entra em cena.

Caminho (achado com a disassembly; NOTAS.md, "Passo 2"): cena 43, atalho para o que o jogo
faz sozinho depois do chefe (nascimento ligado; as garras soltam 2 clones que morrem pelo script:
FFC5C4 = 2 liga o modo clone-maker, que destrava a cerca da arena, segmento $19 nº 120), câmera
solta, P1 posto no ar em (2800, 880) (corredor do 3º andar), anda para a direita.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xm2  # noqa: E402

P = xm2.P1
EVILMAGNETO = 0x099EF6       # classe do clone de Magneto
CLONE_CHAVES = 0xFFC6F8      # g_SceneVar3B08: bits do segredo; bit 0 = arena do clone ativa
CLONE_MORTES = 0xFFC5C4      # g_CloneMakerKills: clones mortos (2 liga o modo clone-maker)
GANCHO_19 = 0xFFCDFA         # gancho do segmento tipo $19 (instalado pelo modo clone-maker)
NASCE_LIGA = 0xFFC96C        # byte: nascimento ligado (CloneA5 desliga até o chefe morrer)
JANELA_ESQ = 0xFFCC5A        # word: janela de nascimento, esquerda (relativa à câmera)
SEG_PAREDE = 0xFFCE2E + 0x14 * 119   # segmento da parede (flags no +0 do registro)


def vivo(md):
    md.w16(P + xm2.O_VIDA, 0x700)


def l32(md, a, v):
    md.write(a, (v & 0xFFFFFFFF).to_bytes(4, "big"))


def no_ar(md, x, y):
    """Teleporte no ar: posição 24.8, caixa (+$10/+$12), alvo (+$98/+$9A), os dois pontos
    seguros do jogador e sem o bit $200 (preso ao chão) em +$90."""
    l32(md, P + 8, x << 8)
    l32(md, P + 12, y << 8)
    md.w16(P + 0x10, x)
    md.w16(P + 0x12, y - 88)
    md.w16(P + 0x98, x)
    md.w16(P + 0x9A, y)
    for a, v in ((0xFFC01C, x), (0xFFC018, y), (0xFFEE9C, x), (0xFFEE98, y)):
        l32(md, a, v << 8)
    l32(md, P + 0x90, md.r32(P + 0x90) & ~0x200)


def medir(rom):
    md = xm2.abrir(str(rom))
    xm2.entrar(md)
    xm2.com_xmen(md, int(os.environ.get("CLONE_XMEN", xm2.BEAST)), 43)     # o mesmo X-Men nos dois (o sorteio do mod passa pelo título)
    for _ in range(60):
        vivo(md)
        md.run(1)
    cam = md.r32(0xFFCC4A) & 0xFFFFFF   # câmera no rastreio normal já antes do modo clone-maker: pelo
    l32(md, cam + 4, 0x161816)          # caminho do título (passo 5) a câmera do chefe redesenha o plano
    l32(md, cam + 0xC, 0x160FFE)        # inteiro a cada quadro e o jogo quase para (o original também)
    for k in range(50):                 # EVILMAKER nasce; 2 mortes ligam o modo clone-maker
        vivo(md)
        md.w16(JANELA_ESQ, 0xFED4)
        md.w8(NASCE_LIGA, 1)
        if k == 30:
            md.w16(CLONE_MORTES, 2)
        md.run(1)
    for _ in range(120):                # o EVILMAKER liga o modo uns quadros depois
        if md.r32(GANCHO_19) & 0xFFFFFF == 0x099C22:
            break
        vivo(md)
        md.run(1)
    maker = md.r32(GANCHO_19) & 0xFFFFFF == 0x099C22
    cam = md.r32(0xFFCC4A) & 0xFFFFFF   # câmera de volta ao rastreio normal
    l32(md, cam + 4, 0x161816)
    l32(md, cam + 0xC, 0x160FFE)
    for _ in range(7):
        vivo(md)
        md.run(1, "C")
    no_ar(md, 2800, 880)
    for _ in range(40):
        vivo(md)
        md.run(1)
    parede = md.r8(SEG_PAREDE)
    xmax, clone = 0, False
    for _ in range(300):
        vivo(md)
        md.run(1, "RIGHT")
        xmax = max(xmax, xm2.pos(md)[0])
        clone = clone or bool(xm2.objetos(md, EVILMAGNETO))
        if clone and md.r16(CLONE_CHAVES) & 1:
            break
    return {"maker": maker, "parede_flags": parede, "xmax": xmax, "clone": clone,
            "arena": md.r16(CLONE_CHAVES) & 1}


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(xm2.ROM_MOD)
    r = subprocess.run([sys.executable, __file__, "--medir", str(xm2.ROM_ORIGINAL)],
                       capture_output=True, text=True, env=os.environ)
    assert r.returncode == 0, f"medir original falhou: {r.stderr[-500:]}"
    o = json.loads(r.stdout.strip().splitlines()[-1])
    m = medir(rom)
    print("original:", o)
    print("mod:     ", m)
    assert o["maker"] and m["maker"], "atalho do modo clone-maker não pegou"
    assert not o["clone"] and o["xmax"] < 2880, f"na original passou da parede: {o}"
    assert m["clone"] and m["arena"] and m["xmax"] > 3064, f"no mod não chegou ao clone: {m}"
    print(f"OK clone de Magneto: parede em x 2880, original para em {o['xmax']}, mod chega a {m['xmax']}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--medir":
        print(json.dumps(medir(sys.argv[2])))
        sys.exit(0)
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
