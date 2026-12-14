"""Relatório em texto do roteiro, como anotação na margem do mapa."""

from .core import fmt_brl, fmt_num


def relatorio(a):
    linhas = []
    linhas.append(f"ARA 490 Roteiro — {a['titulo']}")
    linhas.append("=" * 64)
    linhas.append(f"Estimativa: {a['estimativa']}.")
    linhas.append(f"Velocidade média assumida: {fmt_num(a['velocidade_kmh'], 0)} km/h "
                  "(só para estimar horas de deslocamento).")
    linhas.append("")
    linhas.append("PARADAS (na ordem do roteiro)")
    for i, p in enumerate(a["paradas"], 1):
        nota = f" — {p['notas']}" if p["notas"] else ""
        linhas.append(f"  {i}. [dia {p['dia']}] {p['nome']} "
                      f"({fmt_num(p['lat'], 4)}, {fmt_num(p['lon'], 4)}){nota}")
    linhas.append("")
    linhas.append("TRECHOS (linha reta, haversine)")
    if a["trechos"]:
        for t in a["trechos"]:
            rumo = "—" if t["rumo_graus"] is None else f"{fmt_num(t['rumo_graus'], 1)}° {t['ponto_cardeal']}"
            linhas.append(f"  {t['de']} → {t['para']}: {fmt_num(t['km'])} km, "
                          f"rumo {rumo}, ~{fmt_num(t['horas_estimadas'])} h "
                          f"(chega no dia {t['dia_chegada']})")
    else:
        linhas.append("  (uma parada só: nenhum trecho)")
    linhas.append(f"  TOTAL: {fmt_num(a['total_km'])} km em linha reta, "
                  f"~{fmt_num(a['horas_estimadas_total'])} h de deslocamento estimado")
    if a["maior_trecho"]:
        m = a["maior_trecho"]
        linhas.append(f"  Maior trecho: {m['de']} → {m['para']} ({fmt_num(m['km'])} km); "
                      f"média de {fmt_num(a['media_km_por_trecho'])} km por trecho")
    linhas.append("")
    linhas.append(f"DISTRIBUIÇÃO POR DIAS ({a['n_dias']} dia(s))")
    for d in a["dias"]:
        nomes = ", ".join(d["paradas"]) if d["paradas"] else "(sem paradas)"
        linhas.append(f"  Dia {d['dia']}: {nomes} — {fmt_num(d['km_chegada'])} km de chegada")
    linhas.append("")
    orc = a["orcamento"]
    linhas.append("ORÇAMENTO POR CATEGORIA")
    if orc["categorias"]:
        for c in orc["categorias"]:
            linhas.append(f"  {c['categoria']:<16} {fmt_brl(c['valor']):>12}  "
                          f"({fmt_num(c['percentual'], 1)}%)")
    else:
        linhas.append("  (nenhuma categoria informada)")
    linhas.append(f"  {'TOTAL':<16} {fmt_brl(orc['total']):>12}  "
                  f"({fmt_brl(orc['por_dia'])} por dia)")
    linhas.append("")
    chk = a["checklist"]
    linhas.append(f"CHECKLIST DE VIAGEM — {chk['feitos']}/{chk['total']} "
                  f"({fmt_num(chk['percentual'], 1)}%)")
    for item in chk["itens"]:
        marca = "[x]" if item["feito"] else "[ ]"
        linhas.append(f"  {marca} {item['item']}")
    if a["alertas"]:
        linhas.append("")
        linhas.append("ANOTAÇÕES NA MARGEM")
        for alerta in a["alertas"]:
            linhas.append(f"  ! {alerta}")
    return "\n".join(linhas) + "\n"
