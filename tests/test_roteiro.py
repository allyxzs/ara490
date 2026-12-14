import io
import json
import math
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from roteiro import cli
from roteiro.core import (analisar, demo, fmt_brl, fmt_num, haversine_km,
                          ponto_cardeal, rumo_graus, validar)
from roteiro.grafico import gerar_svg, projetar
from roteiro.report import relatorio
from roteiro.server import criar_servidor
from roteiro.web import pagina


def roteiro_minimo(**extra):
    base = {"titulo": "Teste",
            "paradas": [{"nome": "A", "lat": 0, "lon": 0, "dia": 1},
                        {"nome": "B", "lat": 0, "lon": 1, "dia": 2}]}
    base.update(extra)
    return base


class TestGeometria(unittest.TestCase):
    def test_um_grau_de_latitude(self):
        self.assertAlmostEqual(haversine_km(0, 0, 1, 0), 111.195, places=3)

    def test_um_grau_de_longitude_no_equador(self):
        self.assertAlmostEqual(haversine_km(0, 0, 0, 1), 111.195, places=3)

    def test_mesmo_ponto_zero(self):
        self.assertEqual(haversine_km(-20.0, -43.0, -20.0, -43.0), 0.0)
        self.assertIsNone(rumo_graus(-20.0, -43.0, -20.0, -43.0))

    def test_antipodas(self):
        self.assertAlmostEqual(haversine_km(0, 0, 0, 180), math.pi * 6371.0088, places=2)

    def test_rumos_cardeais(self):
        self.assertAlmostEqual(rumo_graus(0, 0, 1, 0), 0.0, places=6)
        self.assertAlmostEqual(rumo_graus(0, 0, 0, 1), 90.0, places=6)
        self.assertAlmostEqual(rumo_graus(0, 0, -1, 0), 180.0, places=6)
        self.assertAlmostEqual(rumo_graus(0, 0, 0, -1), 270.0, places=6)

    def test_ponto_cardeal(self):
        self.assertEqual([ponto_cardeal(r) for r in (0, 45, 90, 135, 180, 225, 270, 315)],
                         ["N", "NE", "L", "SE", "S", "SO", "O", "NO"])
        self.assertEqual(ponto_cardeal(359), "N")
        self.assertEqual(ponto_cardeal(None), "—")


class TestDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = demo()

    def test_ancoras_distancia(self):
        self.assertEqual(self.a["total_km"], 217.43)
        self.assertEqual(self.a["horas_estimadas_total"], 3.11)
        self.assertEqual(self.a["media_km_por_trecho"], 43.49)
        maior = self.a["maior_trecho"]
        self.assertEqual((maior["de"], maior["para"], maior["km"]),
                         ("Congonhas", "São João del-Rei", 81.96))

    def test_ancoras_trechos(self):
        kms = [t["km"] for t in self.a["trechos"]]
        self.assertEqual(kms, [68.87, 9.07, 48.06, 81.96, 9.47])
        self.assertEqual([t["ponto_cardeal"] for t in self.a["trechos"]],
                         ["SE", "L", "O", "SO", "L"])

    def test_ancoras_dias(self):
        self.assertEqual(self.a["n_dias"], 4)
        self.assertEqual([d["km_chegada"] for d in self.a["dias"]],
                         [68.87, 9.07, 130.02, 9.47])
        self.assertEqual(self.a["dias"][2]["paradas"],
                         ["Congonhas", "São João del-Rei"])

    def test_ancoras_orcamento(self):
        orc = self.a["orcamento"]
        self.assertEqual(orc["total"], 2800.0)
        self.assertEqual(orc["por_dia"], 700.0)
        self.assertEqual(orc["maior_categoria"], "hospedagem")
        self.assertEqual(orc["categorias"][0]["percentual"], 34.3)
        self.assertAlmostEqual(sum(c["percentual"] for c in orc["categorias"]),
                               100.0, places=1)

    def test_ancoras_checklist(self):
        chk = self.a["checklist"]
        self.assertEqual((chk["feitos"], chk["total"], chk["percentual"]), (5, 8, 62.5))
        self.assertEqual(len(chk["pendentes"]), 3)
        self.assertEqual(self.a["alertas"], [])

    def test_demo_deterministica(self):
        self.assertEqual(demo(), demo())
        self.assertEqual(relatorio(demo()), relatorio(demo()))

    def test_exemplo_igual_a_demo(self):
        dados = json.loads((RAIZ / "exemplo" / "estrada-real.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(analisar(dados)["total_km"], 217.43)

    def test_relatorio_contem_estimativa(self):
        texto = relatorio(self.a)
        self.assertIn("linha reta", texto)
        self.assertIn("217,43 km", texto)
        self.assertIn("R$ 2.800,00", texto)
        self.assertIn("5/8 (62,5%)", texto)


class TestAnalise(unittest.TestCase):
    def test_categorias_duplicadas_somam(self):
        a = analisar(roteiro_minimo(orcamento=[
            {"categoria": "Transporte", "valor": 100},
            {"categoria": "transporte", "valor": 50.5},
            {"categoria": "passeios", "valor": 49.5}]))
        self.assertEqual(a["orcamento"]["total"], 200.0)
        self.assertEqual(a["orcamento"]["categorias"][0],
                         {"categoria": "transporte", "valor": 150.5,
                          "percentual": 75.2})

    def test_dia_sem_paradas_e_alerta(self):
        r = roteiro_minimo()
        r["paradas"][1]["dia"] = 3
        a = analisar(r)
        self.assertEqual(a["n_dias"], 3)
        self.assertEqual(a["dias"][1]["paradas"], [])
        self.assertTrue(any("dia 2 sem paradas" in x for x in a["alertas"]))

    def test_trecho_longo_alerta(self):
        r = roteiro_minimo()
        r["paradas"][1]["lon"] = 10  # ~1.112 km em linha reta
        a = analisar(r)
        self.assertTrue(any("trecho longo" in x for x in a["alertas"]))

    def test_uma_parada_so(self):
        a = analisar({"paradas": [{"nome": "Casa", "lat": -20, "lon": -43, "dia": 1}]})
        self.assertEqual(a["total_km"], 0.0)
        self.assertEqual(a["trechos"], [])
        self.assertIsNone(a["maior_trecho"])
        self.assertIn("nenhum trecho", relatorio(a))

    def test_checklist_textos_simples(self):
        a = analisar(roteiro_minimo(checklist=["documentos", "lanche"]))
        self.assertEqual(a["checklist"]["total"], 2)
        self.assertEqual(a["checklist"]["feitos"], 0)

    def test_velocidade_customizada(self):
        a = analisar(roteiro_minimo(velocidade_kmh=111.195))
        self.assertAlmostEqual(a["horas_estimadas_total"], 1.0, places=2)


class TestValidacao(unittest.TestCase):
    def assert_invalido(self, roteiro, trecho):
        with self.assertRaises(ValueError) as ctx:
            validar(roteiro)
        self.assertIn(trecho, str(ctx.exception))

    def test_lat_fora(self):
        r = roteiro_minimo(); r["paradas"][0]["lat"] = 91
        self.assert_invalido(r, "lat")

    def test_lon_fora(self):
        r = roteiro_minimo(); r["paradas"][0]["lon"] = -181
        self.assert_invalido(r, "lon")

    def test_sem_paradas(self):
        self.assert_invalido({"paradas": []}, "paradas")

    def test_nome_vazio(self):
        r = roteiro_minimo(); r["paradas"][0]["nome"] = "  "
        self.assert_invalido(r, "nome")

    def test_dia_invalido(self):
        r = roteiro_minimo(); r["paradas"][0]["dia"] = 0
        self.assert_invalido(r, "dia")

    def test_valor_negativo(self):
        self.assert_invalido(
            roteiro_minimo(orcamento=[{"categoria": "x", "valor": -1}]), "negativo")

    def test_bool_nao_e_numero(self):
        r = roteiro_minimo(); r["paradas"][0]["lat"] = True
        self.assert_invalido(r, "número")

    def test_nao_objeto(self):
        self.assert_invalido([1, 2], "objeto")


class TestFormatoEGrafico(unittest.TestCase):
    def test_fmt_pt_br(self):
        self.assertEqual(fmt_num(1234.5), "1.234,50")
        self.assertEqual(fmt_num(62.5, 1), "62,5")
        self.assertEqual(fmt_brl(2800), "R$ 2.800,00")

    def test_grafico_byte_a_byte(self):
        esperado = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(gerar_svg(demo()), esperado)

    def test_grafico_escapa_e_contem_valores(self):
        a = analisar({"titulo": "Rota <b>&</b>",
                      "paradas": [{"nome": "A<B", "lat": 0, "lon": 0, "dia": 1},
                                  {"nome": "C", "lat": 1, "lon": 1, "dia": 1}]})
        svg = gerar_svg(a)
        self.assertIn("A&lt;B", svg)
        self.assertNotIn("<b>", svg)

    def test_projecao_uma_parada(self):
        pontos = projetar([{"lat": -20, "lon": -43}], 0, 0, 100, 100)
        self.assertEqual(pontos, [(50.0, 50.0)])


class TestCli(unittest.TestCase):
    def rodar(self, *args):
        saida, erro = io.StringIO(), io.StringIO()
        with redirect_stdout(saida), redirect_stderr(erro):
            codigo = cli.main(list(args))
        return codigo, saida.getvalue(), erro.getvalue()

    def test_demo_e_help(self):
        codigo, saida, _ = self.rodar("demo")
        self.assertEqual(codigo, 0)
        self.assertIn("217,43 km", saida)
        codigo, saida, _ = self.rodar("help")
        self.assertEqual(codigo, 0)
        self.assertIn("127.0.0.1:4900", saida)

    def test_comando_desconhecido(self):
        codigo, _, erro = self.rodar("voar")
        self.assertEqual(codigo, 2)
        self.assertIn("desconhecido", erro)

    def test_analise_arquivo(self):
        codigo, saida, _ = self.rodar(
            "analise", str(RAIZ / "exemplo" / "estrada-real.json"))
        self.assertEqual(codigo, 0)
        self.assertIn("R$ 700,00 por dia", saida)

    def test_analise_invalida(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "ruim.json"
            caminho.write_text('{"paradas": []}', encoding="utf-8")
            codigo, _, erro = self.rodar("analise", str(caminho))
        self.assertEqual(codigo, 2)
        self.assertIn("paradas", erro)

    def test_grafico_tmp(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "g.svg"
            codigo, _, _ = self.rodar("grafico", str(destino))
            self.assertEqual(codigo, 0)
            self.assertEqual(destino.read_text(encoding="utf-8"),
                             (RAIZ / "assets" / "grafico.svg")
                             .read_text(encoding="utf-8"))


class TestWebEServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor("127.0.0.1", 0)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, caminho, metodo="GET", corpo=None):
        dados = None if corpo is None else json.dumps(corpo).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{caminho}", data=dados, method=metodo,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_pagina_mapa_dobravel(self):
        status, html = self.pedir("/")
        self.assertEqual(status, 200)
        self.assertIn("Dobre o mapa, não o orçamento.", html)
        self.assertIn("217,43 km", html)
        self.assertIn("linha reta", html)
        self.assertNotIn("https://", html.replace("http://www.w3.org", ""))

    def test_api_saude_e_demo(self):
        status, corpo = self.pedir("/api/saude")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        status, corpo = self.pedir("/api/demo")
        self.assertEqual(json.loads(corpo)["total_km"], 217.43)

    def test_api_analise_ok_e_400(self):
        status, corpo = self.pedir("/api/analise", "POST", roteiro_minimo())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["total_km"], 111.2)
        status, corpo = self.pedir("/api/analise", "POST", {"paradas": []})
        self.assertEqual(status, 400)
        self.assertIn("erro", json.loads(corpo))

    def test_404_e_405(self):
        self.assertEqual(self.pedir("/nada")[0], 404)
        self.assertEqual(self.pedir("/api/analise")[0], 405)
        self.assertEqual(self.pedir("/", "PUT", {})[0], 405)
        self.assertEqual(self.pedir("/api/demo", "POST", {})[0], 405)

    def test_pagina_sem_rede_externa(self):
        html = pagina()
        for proibido in ("cdn", "googleapis", "unpkg"):
            self.assertNotIn(proibido, html)


if __name__ == "__main__":
    unittest.main()
