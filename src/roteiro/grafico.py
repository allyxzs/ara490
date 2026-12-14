"""Gráfico SVG determinístico: mapa esquemático da rota + orçamento.

Projeção equirretangular simples (longitude corrigida pelo cosseno da
latitude média). É um esquema para enxergar a ordem das paradas, não um
mapa cartográfico.
"""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

from .core import fmt_brl, fmt_num

LARGURA, ALTURA = 820, 520


def projetar(paradas, x0, y0, largura, altura):
    """Devolve [(x, y), ...] projetando lat/lon na caixa dada."""
    lat_media = sum(p["lat"] for p in paradas) / len(paradas)
    correcao = max(0.2, math.cos(math.radians(lat_media)))
    xs = [p["lon"] * correcao for p in paradas]
    ys = [p["lat"] for p in paradas]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    # Folga mínima para roteiros de uma parada só ou pontos colados.
    if max_x - min_x < 0.2:
        min_x -= 0.1
        max_x += 0.1
    if max_y - min_y < 0.2:
        min_y -= 0.1
        max_y += 0.1
    folga_x = (max_x - min_x) * 0.12
    folga_y = (max_y - min_y) * 0.12
    min_x -= folga_x
    max_x += folga_x
    min_y -= folga_y
    max_y += folga_y
    pontos = []
    for x, y in zip(xs, ys):
        px = x0 + (x - min_x) / (max_x - min_x) * largura
        py = y0 + altura - (y - min_y) / (max_y - min_y) * altura
        pontos.append((round(px, 1), round(py, 1)))
    return pontos


def gerar_svg(a):
    """SVG (texto) da análise `a`, byte a byte determinístico."""
    pontos = projetar(a["paradas"], 60, 70, 520, 300)
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{ALTURA}" '
        f'viewBox="0 0 {LARGURA} {ALTURA}" font-family="Georgia, serif">',
        '<rect width="820" height="520" fill="#f4ecd8"/>',
        # vincos do mapa dobrado
        '<line x1="205" y1="0" x2="205" y2="520" stroke="#d8c9a3" stroke-width="2"/>',
        '<line x1="410" y1="0" x2="410" y2="520" stroke="#d8c9a3" stroke-width="2"/>',
        '<line x1="615" y1="0" x2="615" y2="520" stroke="#d8c9a3" stroke-width="2"/>',
        '<line x1="0" y1="260" x2="820" y2="260" stroke="#d8c9a3" stroke-width="2"/>',
        f'<text x="40" y="42" font-size="21" font-weight="bold" fill="#274156">'
        f'{escape(a["titulo"])}</text>',
        f'<text x="40" y="64" font-size="13" fill="#6b5b3e">ARA 490 Roteiro · '
        f'{fmt_num(a["total_km"])} km em linha reta (estimativa haversine, não é estrada) · '
        f'{a["n_dias"]} dia(s)</text>',
    ]
    if len(pontos) > 1:
        caminho = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
        partes.append(
            f'<polyline points="{caminho}" fill="none" stroke="#b3271e" '
            'stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    for i, (p, (x, y)) in enumerate(zip(a["paradas"], pontos), 1):
        partes.append(f'<circle cx="{x:.1f}" cy="{y + 4:.1f}" r="11" fill="#00000022"/>')
        partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="#b3271e" '
                      'stroke="#fff8e7" stroke-width="2"/>')
        partes.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" font-weight="bold" '
                      f'fill="#fff8e7" text-anchor="middle">{i}</text>')
        ancora = "start" if x < 480 else "end"
        dx = 16 if ancora == "start" else -16
        # alterna acima/abaixo para paradas vizinhas não colidirem
        dy = -14 if i % 2 else 22
        partes.append(f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" font-size="13" '
                      f'fill="#274156" text-anchor="{ancora}">{escape(p["nome"])}</text>')
        partes.append(f'<text x="{x + dx:.1f}" y="{y + dy + 14:.1f}" font-size="11" '
                      f'fill="#6b5b3e" text-anchor="{ancora}">dia {p["dia"]}</text>')

    # Orçamento em barras, na margem direita do mapa.
    orc = a["orcamento"]
    partes.append('<text x="620" y="96" font-size="15" font-weight="bold" '
                  'fill="#274156">Orçamento</text>')
    maior = max((c["valor"] for c in orc["categorias"]), default=0.0)
    y = 112
    for c in orc["categorias"][:8]:
        largura = 150.0 * c["valor"] / maior if maior else 0.0
        partes.append(f'<text x="620" y="{y}" font-size="12" fill="#274156">'
                      f'{escape(c["categoria"])}</text>')
        partes.append(f'<rect x="620" y="{y + 5}" width="{largura:.1f}" height="11" '
                      'fill="#2e6f5e"/>')
        partes.append(f'<text x="620" y="{y + 31}" font-size="11" fill="#6b5b3e">'
                      f'{fmt_brl(c["valor"])} · {fmt_num(c["percentual"], 1)}%</text>')
        y += 42
    partes.append(f'<text x="620" y="{y + 8}" font-size="13" font-weight="bold" '
                  f'fill="#b3271e">total {fmt_brl(orc["total"])}</text>')
    partes.append(f'<text x="620" y="{y + 28}" font-size="12" fill="#6b5b3e">'
                  f'{fmt_brl(orc["por_dia"])} por dia</text>')

    chk = a["checklist"]
    partes.append(f'<text x="40" y="492" font-size="13" fill="#274156">'
                  f'Checklist: {chk["feitos"]}/{chk["total"]} '
                  f'({fmt_num(chk["percentual"], 1)}%)</text>')
    partes.append('<text x="780" y="492" font-size="12" fill="#6b5b3e" '
                  'text-anchor="end">esquema sem escala cartográfica</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
