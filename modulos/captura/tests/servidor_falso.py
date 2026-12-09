"""Servidor HTTP falso: duplo de C4 (identificação) e dos consumidores de E3 (CONTRATOS §6)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class ServidorFalso:
    def __init__(self):
        self.requisicoes: list[dict] = []
        self.respostas: list[int] = []  # fila de status; vazia → 202
        self._trava = threading.Lock()
        dono = self

        class Tratador(BaseHTTPRequestHandler):
            def do_POST(self):
                tamanho = int(self.headers.get("Content-Length") or 0)
                corpo = self.rfile.read(tamanho)
                with dono._trava:
                    dono.requisicoes.append(
                        {
                            "caminho": self.path,
                            "cabecalhos": {k.lower(): v for k, v in self.headers.items()},
                            "corpo": json.loads(corpo) if corpo else None,
                        }
                    )
                    status = dono.respostas.pop(0) if dono.respostas else 202
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *_):
                pass

        self._http = ThreadingHTTPServer(("127.0.0.1", 0), Tratador)
        self.url = f"http://127.0.0.1:{self._http.server_address[1]}"
        self._thread = threading.Thread(target=self._http.serve_forever, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._http.shutdown()
        self._http.server_close()
