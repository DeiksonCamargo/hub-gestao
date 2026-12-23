"""Mostra a página localmente com o estilo do portfólio, como no GitHub Pages.

Espera o repositório DeiksonCamargo.github.io ao lado deste.
"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SITE = RAIZ / "site"
PORTFOLIO = RAIZ.parent / "DeiksonCamargo.github.io"
BASE = "/planejado-x-realizado/"


class Paginas(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.startswith(BASE):
            self.directory = str(SITE)
            return super().translate_path("/" + path.removeprefix(BASE))
        self.directory = str(PORTFOLIO)
        return super().translate_path(path)


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"http://127.0.0.1:{porta}{BASE}")
    ThreadingHTTPServer(("127.0.0.1", porta), partial(Paginas, directory=str(PORTFOLIO))).serve_forever()
