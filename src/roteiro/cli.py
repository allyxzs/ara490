"""CLI do ARA 490 Roteiro: demo, analise, grafico, serve e help."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .core import analisar, demo
from .grafico import gerar_svg
from .report import relatorio
from .server import HOST, PORTA, servir

AJUDA = """ARA 490 Roteiro — Dobre o mapa, não o orçamento.
Planejador de roteiro de viagem 100% local (Python, só biblioteca padrão).

Uso:
  ara490 demo                 roteiro de demonstração (determinístico)
  ara490 analise <arquivo>    analisa um roteiro em JSON (veja exemplo/)
  ara490 grafico [arquivo]    gera o mapa SVG (padrão: assets/grafico.svg)
  ara490 serve                mapa web em http://127.0.0.1:4900
  ara490 help                 esta ajuda

As coordenadas são informadas por você: sem geocodificação externa e sem
rede. As distâncias são estimativas em linha reta (haversine), não de
estrada. Nada sai desta máquina.
"""


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    comando = args[0] if args else "help"
    resto = args[1:]

    if comando in ("help", "--help", "-h"):
        print(AJUDA, end="")
        return 0
    if comando == "demo":
        print(relatorio(demo()), end="")
        return 0
    if comando == "analise":
        if len(resto) != 1:
            print("uso: ara490 analise <arquivo.json>", file=sys.stderr)
            return 2
        try:
            roteiro = json.loads(Path(resto[0]).read_text(encoding="utf-8"))
        except OSError as exc:
            print(f"erro ao ler {resto[0]}: {exc.strerror or exc}", file=sys.stderr)
            return 2
        except json.JSONDecodeError as exc:
            print(f"erro: {resto[0]} não é JSON válido ({exc})", file=sys.stderr)
            return 2
        try:
            print(relatorio(analisar(roteiro)), end="")
        except ValueError as exc:
            print(f"erro no roteiro: {exc}", file=sys.stderr)
            return 2
        return 0
    if comando == "grafico":
        destino = Path(resto[0]) if resto else Path("assets/grafico.svg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(gerar_svg(demo()), encoding="utf-8")
        print(f"gráfico escrito em {destino}")
        return 0
    if comando == "serve":
        servir(HOST, PORTA)
        return 0
    print(f"comando desconhecido: {comando}\n", file=sys.stderr)
    print(AJUDA, end="", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
