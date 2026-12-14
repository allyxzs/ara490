"""Servidor web local: só 127.0.0.1:4900, API JSON 200/400/404/405."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import analisar, demo
from .web import pagina

HOST = "127.0.0.1"
PORTA = 4900
LIMITE_CORPO = 1_000_000


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA490Roteiro/1.0"

    def log_message(self, *args):  # silêncio: ferramenta local
        pass

    def _enviar(self, status, corpo, tipo="application/json; charset=utf-8"):
        dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _json(self, status, objeto):
        self._enviar(status, json.dumps(objeto, ensure_ascii=False))

    def _rota(self):
        return self.path.split("?", 1)[0].rstrip("/") or "/"

    def do_GET(self):
        rota = self._rota()
        if rota == "/":
            self._enviar(200, pagina(), "text/html; charset=utf-8")
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "agente": "ara490", "nome": "Roteiro",
                             "porta": PORTA})
        elif rota == "/api/demo":
            self._json(200, demo())
        elif rota == "/api/analise":
            self._json(405, {"erro": "use POST /api/analise com o roteiro em JSON"})
        else:
            self._json(404, {"erro": f"rota não encontrada: {rota}"})

    def do_POST(self):
        rota = self._rota()
        if rota != "/api/analise":
            if rota in ("/", "/api/saude", "/api/demo"):
                self._json(405, {"erro": f"POST não permitido em {rota}"})
            else:
                self._json(404, {"erro": f"rota não encontrada: {rota}"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = -1
        if tamanho < 0 or tamanho > LIMITE_CORPO:
            self._json(400, {"erro": "corpo ausente ou grande demais (máx. 1 MB)"})
            return
        bruto = self.rfile.read(tamanho)
        try:
            roteiro = json.loads(bruto.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._json(400, {"erro": "o corpo deve ser um JSON válido em UTF-8"})
            return
        try:
            self._json(200, analisar(roteiro))
        except ValueError as exc:
            self._json(400, {"erro": str(exc)})

    def _metodo_nao_permitido(self):
        self._json(405, {"erro": f"método {self.command} não permitido"})

    do_PUT = _metodo_nao_permitido
    do_DELETE = _metodo_nao_permitido
    do_PATCH = _metodo_nao_permitido


def criar_servidor(host=HOST, porta=PORTA):
    return ThreadingHTTPServer((host, porta), Manipulador)


def servir(host=HOST, porta=PORTA):
    servidor = criar_servidor(host, porta)
    print(f"ARA 490 Roteiro em http://{host}:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nAté a próxima viagem.")
    finally:
        servidor.server_close()
