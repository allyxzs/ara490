#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820×460) da saída real da demo.

Desenha o mapa rodoviário dobrável com PIL: papel com vincos, rota à
caneta vermelha sendo riscada alfinete a alfinete e os valores-âncora
calculados pelo próprio núcleo (nada de número digitado à mão).
Requer Pillow apenas para gerar os assets; a ferramenta usa só stdlib.
"""

import sys

sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from PIL import Image, ImageDraw, ImageFont

from roteiro.core import demo, fmt_brl, fmt_num
from roteiro.grafico import projetar

RAIZ = Path(__file__).resolve().parent.parent
L, A = 820, 460
PAPEL = (244, 236, 216)
TINTA = (39, 65, 86)
VERMELHO = (179, 39, 30)
VERDE = (46, 111, 94)
MARROM = (107, 91, 62)
AZUL_CANETA = (36, 86, 166)

FONTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def fonte(tamanho, negrito=False):
    caminho = FONTES[0] if negrito else FONTES[1]
    try:
        return ImageFont.truetype(caminho, tamanho)
    except OSError:
        return ImageFont.load_default()


def desenhar(a, progresso=1.0, legenda=None):
    """progresso 0..1 risca a rota trecho a trecho."""
    img = Image.new("RGB", (L, A), (51, 82, 63))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([14, 12, L - 14, A - 12], fill=PAPEL)
    # vincos da dobra
    for x in (215, 410, 605):
        d.line([x, 12, x, A - 12], fill=(216, 201, 163), width=3)
        d.line([x + 3, 12, x + 3, A - 12], fill=(255, 249, 232), width=2)
    d.line([14, 236, L - 14, 236], fill=(216, 201, 163), width=3)
    # capa do mapa
    d.rectangle([14, 12, L - 14, 74], fill=TINTA)
    d.rectangle([14, 74, L - 14, 80], fill=VERMELHO)
    d.text((34, 20), "ARA 490 · ROTEIRO", font=fonte(13, True), fill=(232, 200, 122))
    d.text((34, 38), "Dobre o mapa, não o orçamento.", font=fonte(21, True),
           fill=(244, 236, 216))
    d.text((610, 30), "100% local", font=fonte(16, True), fill=(232, 200, 122))
    d.text((610, 52), "127.0.0.1:4900", font=fonte(13), fill=(217, 226, 234))

    # área do mapa
    d.rectangle([34, 96, 548, 396], outline=TINTA, width=2)
    for gx in range(90, 548, 56):
        d.line([gx, 96, gx, 396], fill=(39, 65, 86, 28), width=1)
    for gy in range(140, 396, 56):
        d.line([34, gy, 548, gy], fill=(39, 65, 86, 28), width=1)
    # rio e estradas de fundo
    d.line([(34, 350), (180, 320), (320, 355), (470, 310), (548, 330)],
           fill=(127, 168, 201), width=8)
    d.line([(34, 230), (220, 215), (400, 245), (548, 205)],
           fill=(227, 211, 161), width=11)
    for raio in ((86, 38), (54, 23)):
        d.ellipse([120 - raio[0], 160 - raio[1], 120 + raio[0], 160 + raio[1]],
                  outline=(160, 175, 140), width=2)

    pontos = projetar(a["paradas"], 70, 120, 430, 240)
    n_trechos = len(pontos) - 1
    feitos = progresso * n_trechos
    for i in range(n_trechos):
        x1, y1 = pontos[i]
        x2, y2 = pontos[i + 1]
        if feitos >= i + 1:
            d.line([x1, y1, x2, y2], fill=VERMELHO, width=4)
        elif feitos > i:
            f = feitos - i
            d.line([x1, y1, x1 + (x2 - x1) * f, y1 + (y2 - y1) * f],
                   fill=VERMELHO, width=4)
    desloc = [(14, -22), (-92, 14), (14, -24), (-118, -6), (-8, 16), (14, -24)]
    visiveis = 1 + int(feitos + 0.999) if progresso < 1 else len(pontos)
    for i, (p, (x, y)) in enumerate(zip(a["paradas"], pontos)):
        if i >= visiveis:
            break
        d.ellipse([x - 10, y + 8, x + 12, y + 15], fill=(0, 0, 0, 45))
        d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=VERMELHO,
                  outline=(255, 248, 231), width=3)
        d.text((x, y), str(i + 1), font=fonte(13, True), fill=(255, 248, 231),
               anchor="mm")
        dx, dy = desloc[i % len(desloc)]
        d.text((x + dx, y + dy), p["nome"], font=fonte(14, True), fill=TINTA)
        d.text((x + dx, y + dy + 16), f"dia {p['dia']}", font=fonte(11), fill=MARROM)
    d.text((500, 104), "N ↑", font=fonte(15, True), fill=TINTA)

    # índice na margem direita
    d.rectangle([566, 96, 786, 396], outline=(138, 118, 72), width=2)
    d.text((580, 106), "ÍNDICE DE PARADAS", font=fonte(13, True), fill=TINTA)
    y = 128
    for i, p in enumerate(a["paradas"], 1):
        d.ellipse([580, y, 600, y + 20], fill=VERMELHO)
        d.text((590, y + 10), str(i), font=fonte(11, True),
               fill=(255, 248, 231), anchor="mm")
        d.text((608, y + 1), p["nome"], font=fonte(14, True), fill=TINTA)
        d.text((608, y + 18), f"dia {p['dia']}", font=fonte(11), fill=MARROM)
        y += 34
    d.line([580, y + 2, 772, y + 2], fill=(138, 118, 72), width=1)
    orc, chk = a["orcamento"], a["checklist"]
    d.text((580, y + 10), f"{fmt_num(a['total_km'])} km em linha reta",
           font=fonte(15, True), fill=VERMELHO)
    d.text((580, y + 32), f"{fmt_brl(orc['total'])} · {fmt_brl(orc['por_dia'])}/dia",
           font=fonte(12.5), fill=TINTA)
    d.text((580, y + 52), f"checklist {chk['feitos']}/{chk['total']} "
           f"({fmt_num(chk['percentual'], 1)}%)", font=fonte(12.5), fill=VERDE)

    texto = legenda or f"{a['titulo']} — linha reta (haversine)"
    d.text((34, 410), texto, font=fonte(13.5), fill=AZUL_CANETA)
    d.text((34, 430), "boa viagem!  sair cedo no dia 1",
           font=fonte(13), fill=VERMELHO)
    return img


def main():
    a = demo()
    destino = RAIZ / "assets"
    destino.mkdir(exist_ok=True)
    desenhar(a).save(destino / "print.png")

    quadros = []
    total_trechos = len(a["trechos"])
    for passo in range(13):
        progresso = passo / 12
        if passo == 0:
            legenda = "1. Belo Horizonte — saída cedo, tanque cheio"
        elif passo == 12:
            legenda = (f"total: {fmt_num(a['total_km'])} km em linha reta · "
                       f"{fmt_brl(a['orcamento']['total'])} em {a['n_dias']} dias")
        else:
            trecho = min(total_trechos - 1, int(progresso * total_trechos))
            t = a["trechos"][trecho]
            legenda = (f"{t['de']} → {t['para']}: {fmt_num(t['km'])} km "
                       f"(rumo {fmt_num(t['rumo_graus'], 1)}° {t['ponto_cardeal']})")
        quadros.append(desenhar(a, progresso, legenda))
    quadros[0].save(destino / "demo.gif", save_all=True,
                    append_images=quadros[1:] + [quadros[-1]] * 4,
                    duration=260, loop=0)
    print(f"assets gerados: {destino / 'print.png'} e {destino / 'demo.gif'} "
          f"({L}×{A}, {len(quadros) + 4} quadros)")


if __name__ == "__main__":
    main()
