"""Núcleo do ARA 490 Roteiro.

Planejador de roteiro de viagem 100% local: as coordenadas são informadas
pelo usuário (sem geocodificação externa, sem rede) e as distâncias são
estimativas em linha reta pela fórmula de haversine — não são distâncias
de estrada.
"""

from __future__ import annotations

import math
from copy import deepcopy

RAIO_TERRA_KM = 6371.0088
VELOCIDADE_PADRAO_KMH = 70.0
TRECHO_LONGO_KM = 600.0

CATEGORIAS_SUGERIDAS = (
    "hospedagem",
    "alimentação",
    "transporte",
    "passeios",
    "compras",
    "imprevistos",
)

# Roteiro de demonstração determinístico (coordenadas aproximadas dos
# centros urbanos, informadas à mão — nenhuma consulta externa).
DEMO = {
    "titulo": "Estrada Real — de Belo Horizonte a Tiradentes",
    "velocidade_kmh": 70,
    "paradas": [
        {"nome": "Belo Horizonte", "lat": -19.9167, "lon": -43.9345, "dia": 1,
         "notas": "saída cedo, tanque cheio"},
        {"nome": "Ouro Preto", "lat": -20.3856, "lon": -43.5035, "dia": 1,
         "notas": "ladeiras: sapato fechado"},
        {"nome": "Mariana", "lat": -20.3786, "lon": -43.4168, "dia": 2,
         "notas": "centro histórico a pé"},
        {"nome": "Congonhas", "lat": -20.5019, "lon": -43.8589, "dia": 3,
         "notas": "profetas de Aleijadinho"},
        {"nome": "São João del-Rei", "lat": -21.1356, "lon": -44.2617, "dia": 3,
         "notas": "chegar antes do sino das seis"},
        {"nome": "Tiradentes", "lat": -21.1108, "lon": -44.1744, "dia": 4,
         "notas": "dia de folga, sem pressa"},
    ],
    "orcamento": [
        {"categoria": "hospedagem", "valor": 960},
        {"categoria": "alimentação", "valor": 720},
        {"categoria": "transporte", "valor": 540},
        {"categoria": "passeios", "valor": 380},
        {"categoria": "imprevistos", "valor": 200},
    ],
    "checklist": [
        {"item": "documentos e CNH", "feito": True},
        {"item": "reserva da hospedagem", "feito": True},
        {"item": "revisão do carro", "feito": True},
        {"item": "troco para pedágio", "feito": True},
        {"item": "mapa offline baixado", "feito": True},
        {"item": "remédios de uso contínuo", "feito": False},
        {"item": "carregador do celular", "feito": False},
        {"item": "lanche de estrada", "feito": False},
    ],
}


def haversine_km(lat1, lon1, lat2, lon2):
    """Distância em linha reta (círculo máximo) entre dois pontos, em km."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    a = min(1.0, max(0.0, a))
    return 2 * RAIO_TERRA_KM * math.asin(math.sqrt(a))


def rumo_graus(lat1, lon1, lat2, lon2):
    """Rumo inicial (0 = norte, 90 = leste) de um ponto ao outro."""
    if lat1 == lat2 and lon1 == lon2:
        return None
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlmb = math.radians(lon2 - lon1)
    x = math.sin(dlmb) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlmb)
    return (math.degrees(math.atan2(x, y)) + 360.0) % 360.0


_PONTOS = ("N", "NE", "L", "SE", "S", "SO", "O", "NO")


def ponto_cardeal(rumo):
    if rumo is None:
        return "—"
    return _PONTOS[int((rumo % 360.0 + 22.5) // 45) % 8]


def _numero(valor, campo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{campo} deve ser um número")
    if not math.isfinite(valor):
        raise ValueError(f"{campo} deve ser finito")
    return float(valor)


def _texto(valor, campo, maximo=120):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} deve ser um texto não vazio")
    texto = valor.strip()
    if len(texto) > maximo:
        raise ValueError(f"{campo} deve ter no máximo {maximo} caracteres")
    return texto


def validar(roteiro):
    """Valida e normaliza um roteiro (dict vindo de JSON). Levanta ValueError."""
    if not isinstance(roteiro, dict):
        raise ValueError("o roteiro deve ser um objeto JSON")
    titulo = roteiro.get("titulo", "Roteiro sem título")
    titulo = _texto(titulo, "titulo", 160)

    velocidade = _numero(roteiro.get("velocidade_kmh", VELOCIDADE_PADRAO_KMH),
                         "velocidade_kmh")
    if not 1 <= velocidade <= 200:
        raise ValueError("velocidade_kmh deve estar entre 1 e 200")

    brutas = roteiro.get("paradas")
    if not isinstance(brutas, list) or not brutas:
        raise ValueError("paradas deve ser uma lista com pelo menos uma parada")
    if len(brutas) > 200:
        raise ValueError("paradas deve ter no máximo 200 itens")
    paradas = []
    for i, p in enumerate(brutas, 1):
        if not isinstance(p, dict):
            raise ValueError(f"paradas[{i}] deve ser um objeto")
        nome = _texto(p.get("nome"), f"paradas[{i}].nome", 80)
        lat = _numero(p.get("lat"), f"paradas[{i}].lat")
        lon = _numero(p.get("lon"), f"paradas[{i}].lon")
        if not -90 <= lat <= 90:
            raise ValueError(f"paradas[{i}].lat deve estar entre -90 e 90")
        if not -180 <= lon <= 180:
            raise ValueError(f"paradas[{i}].lon deve estar entre -180 e 180")
        dia = p.get("dia", 1)
        if isinstance(dia, bool) or not isinstance(dia, int) or not 1 <= dia <= 365:
            raise ValueError(f"paradas[{i}].dia deve ser um inteiro entre 1 e 365")
        notas = p.get("notas", "")
        if not isinstance(notas, str) or len(notas) > 200:
            raise ValueError(f"paradas[{i}].notas deve ser um texto de até 200 caracteres")
        paradas.append({"nome": nome, "lat": lat, "lon": lon, "dia": dia,
                        "notas": notas.strip()})

    orc_bruto = roteiro.get("orcamento", [])
    if not isinstance(orc_bruto, list) or len(orc_bruto) > 200:
        raise ValueError("orcamento deve ser uma lista de até 200 itens")
    orcamento = []
    for i, item in enumerate(orc_bruto, 1):
        if not isinstance(item, dict):
            raise ValueError(f"orcamento[{i}] deve ser um objeto")
        categoria = _texto(item.get("categoria"), f"orcamento[{i}].categoria", 60).lower()
        valor = _numero(item.get("valor"), f"orcamento[{i}].valor")
        if valor < 0:
            raise ValueError(f"orcamento[{i}].valor não pode ser negativo")
        orcamento.append({"categoria": categoria, "valor": round(valor, 2)})

    chk_bruto = roteiro.get("checklist", [])
    if not isinstance(chk_bruto, list) or len(chk_bruto) > 500:
        raise ValueError("checklist deve ser uma lista de até 500 itens")
    checklist = []
    for i, item in enumerate(chk_bruto, 1):
        if isinstance(item, str):
            checklist.append({"item": _texto(item, f"checklist[{i}]", 120), "feito": False})
        elif isinstance(item, dict):
            feito = item.get("feito", False)
            if not isinstance(feito, bool):
                raise ValueError(f"checklist[{i}].feito deve ser true ou false")
            checklist.append({"item": _texto(item.get("item"), f"checklist[{i}].item", 120),
                              "feito": feito})
        else:
            raise ValueError(f"checklist[{i}] deve ser texto ou objeto")

    return {"titulo": titulo, "velocidade_kmh": velocidade, "paradas": paradas,
            "orcamento": orcamento, "checklist": checklist}


def analisar(roteiro):
    """Analisa um roteiro: trechos, dias, orçamento, checklist e alertas."""
    r = validar(roteiro)
    paradas = r["paradas"]
    velocidade = r["velocidade_kmh"]

    trechos = []
    for a, b in zip(paradas, paradas[1:]):
        km = haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
        rumo = rumo_graus(a["lat"], a["lon"], b["lat"], b["lon"])
        trechos.append({
            "de": a["nome"], "para": b["nome"],
            "dia_chegada": b["dia"],
            "km": round(km, 2),
            "rumo_graus": None if rumo is None else round(rumo, 1),
            "ponto_cardeal": ponto_cardeal(rumo),
            "horas_estimadas": round(km / velocidade, 2),
        })
    total_km = round(sum(
        haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
        for a, b in zip(paradas, paradas[1:])), 2)
    maior = max(trechos, key=lambda t: t["km"], default=None)

    primeiro_dia = min(p["dia"] for p in paradas)
    ultimo_dia = max(p["dia"] for p in paradas)
    dias = []
    for dia in range(primeiro_dia, ultimo_dia + 1):
        do_dia = [p["nome"] for p in paradas if p["dia"] == dia]
        km_dia = round(sum(t["km"] for t in trechos if t["dia_chegada"] == dia), 2)
        dias.append({"dia": dia, "paradas": do_dia, "km_chegada": km_dia})

    por_categoria = {}
    for item in r["orcamento"]:
        por_categoria[item["categoria"]] = round(
            por_categoria.get(item["categoria"], 0.0) + item["valor"], 2)
    total_orc = round(sum(por_categoria.values()), 2)
    categorias = [
        {"categoria": nome, "valor": valor,
         "percentual": round(100.0 * valor / total_orc, 1) if total_orc else 0.0}
        for nome, valor in por_categoria.items()
    ]
    categorias.sort(key=lambda c: (-c["valor"], c["categoria"]))
    n_dias = ultimo_dia - primeiro_dia + 1

    feitos = sum(1 for c in r["checklist"] if c["feito"])
    pendentes = [c["item"] for c in r["checklist"] if not c["feito"]]

    alertas = []
    for t in trechos:
        if t["km"] > TRECHO_LONGO_KM:
            alertas.append(
                f"trecho longo: {t['de']} → {t['para']} tem {t['km']:.2f} km "
                f"em linha reta (acima de {TRECHO_LONGO_KM:.0f} km); considere uma parada no meio")
        if t["km"] == 0:
            alertas.append(
                f"trecho de 0 km: {t['de']} e {t['para']} têm as mesmas coordenadas")
    for d in dias:
        if not d["paradas"]:
            alertas.append(f"dia {d['dia']} sem paradas (buraco no roteiro)")
        if len(d["paradas"]) >= 4:
            alertas.append(f"dia {d['dia']} com {len(d['paradas'])} paradas: dia cheio")
    if not r["orcamento"]:
        alertas.append("orçamento vazio: nenhuma categoria informada")
    if r["checklist"] and feitos == len(r["checklist"]):
        alertas.append("checklist completo: boa viagem!")

    return {
        "titulo": r["titulo"],
        "velocidade_kmh": velocidade,
        "estimativa": "distâncias em linha reta (haversine), não de estrada",
        "paradas": paradas,
        "trechos": trechos,
        "total_km": total_km,
        "maior_trecho": maior,
        "media_km_por_trecho": round(total_km / len(trechos), 2) if trechos else 0.0,
        "horas_estimadas_total": round(total_km / velocidade, 2),
        "dias": dias,
        "n_dias": n_dias,
        "orcamento": {
            "categorias": categorias,
            "total": total_orc,
            "por_dia": round(total_orc / n_dias, 2),
            "maior_categoria": categorias[0]["categoria"] if categorias else None,
        },
        "checklist": {
            "itens": r["checklist"],
            "feitos": feitos,
            "total": len(r["checklist"]),
            "percentual": round(100.0 * feitos / len(r["checklist"]), 1) if r["checklist"] else 0.0,
            "pendentes": pendentes,
        },
        "alertas": alertas,
    }


def demo():
    return analisar(deepcopy(DEMO))


def fmt_num(valor, casas=2):
    """1234.5 -> '1.234,50' (pt-BR)."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "\0").replace(".", ",").replace("\0", ".")


def fmt_brl(valor):
    return "R$ " + fmt_num(valor, 2)
