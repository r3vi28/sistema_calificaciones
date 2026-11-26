import json
import db
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "127.0.0.1", 8000


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/estado":
            self.responder(200, {"ok": True})
        else:
            self.responder(404, {"error": "Ruta no encontrada"})

    def responder(self, codigo, datos):
        cuerpo = json.dumps(datos).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(cuerpo))
        self.end_headers()
        self.wfile.write(cuerpo)


db.init()
print(f"Servidor en http://{HOST}:{PORT}")
ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
