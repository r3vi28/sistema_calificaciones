import json
import secrets
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import db
from validar import validar

HOST, PORT = "127.0.0.1", 8000
SESIONES = {}

CAMPOS_CENTRO = ["nombre", "codigo", "direccion", "telefono", "distrito", "regional", "anio_escolar"]
CAMPOS_USUARIO = [
    "usuario", "rol", "nombre", "telefono", "direccion", "correo", "sexo", "nacionalidad", "fecha_nac",
    "estado_civil", "cedula", "otra_actividad", "otra_actividad_desc", "titulo", "especializacion",
]


def solo_admin(u):
    if u["rol"] != "admin":
        raise PermissionError("Solo el administrador puede hacer esto")


def login(u, d, _):
    filas = db.q("SELECT id, nombre, rol, clave FROM usuarios WHERE usuario = ?", (d.get("usuario"),))
    if not filas or filas[0].pop("clave") != db.hash_clave(d.get("clave", "")):
        raise PermissionError("Usuario o clave incorrectos")
    token = secrets.token_hex(16)
    SESIONES[token] = filas[0]
    return {"token": token, "usuario": filas[0], "configurado": bool(db.q("SELECT 1 FROM centro"))}


def ver_centro(u, d, _):
    filas = db.q("SELECT * FROM centro")
    return filas[0] if filas else {}


def guardar_centro(u, d, _):
    solo_admin(u)
    validar(d, ["nombre", "codigo", "direccion", "anio_escolar"])
    db.x(
        f"INSERT OR REPLACE INTO centro (id, {', '.join(CAMPOS_CENTRO)}) VALUES (1{', ?' * len(CAMPOS_CENTRO)})",
        [d.get(c) for c in CAMPOS_CENTRO],
    )


def listar_usuarios(u, d, _):
    solo_admin(u)
    return db.q(f"SELECT id, {', '.join(CAMPOS_USUARIO)} FROM usuarios ORDER BY nombre")


def guardar_usuario(u, d, id_):
    solo_admin(u)
    validar(d, ["usuario", "rol", "nombre", "cedula"] + ([] if id_ else ["clave"]))
    if d.get("otra_actividad") and not d.get("otra_actividad_desc"):
        raise ValueError("Especifique la actividad distinta a la docencia")
    if id_ == u["id"]:
        d["rol"] = "admin"
    valores = [d.get(c) for c in CAMPOS_USUARIO]
    clave = db.hash_clave(d["clave"]) if d.get("clave") else None
    if id_:
        db.x(
            f"UPDATE usuarios SET {', '.join(c + ' = ?' for c in CAMPOS_USUARIO)}, clave = COALESCE(?, clave) WHERE id = ?",
            valores + [clave, id_],
        )
    else:
        db.x(
            f"INSERT INTO usuarios ({', '.join(CAMPOS_USUARIO)}, clave) VALUES ({', '.join('?' * (len(CAMPOS_USUARIO) + 1))})",
            valores + [clave],
        )


def borrar_usuario(u, d, id_):
    solo_admin(u)
    if id_ == u["id"]:
        raise ValueError("No puede borrar su propio usuario")
    db.x("DELETE FROM usuarios WHERE id = ?", (id_,))


def cambiar_clave(u, d, _):
    validar(d, ["clave"])
    db.x("UPDATE usuarios SET clave = ? WHERE id = ?", (db.hash_clave(d["clave"]), u["id"]))


RUTAS = {
    ("GET", "estado"): lambda u, d, _: {"ok": True},
    ("POST", "login"): login,
    ("GET", "centro"): ver_centro,
    ("PUT", "centro"): guardar_centro,
    ("GET", "usuarios"): listar_usuarios,
    ("POST", "usuarios"): guardar_usuario,
    ("PUT", "usuarios"): guardar_usuario,
    ("DELETE", "usuarios"): borrar_usuario,
    ("PUT", "clave"): cambiar_clave,
}
PUBLICAS = {"estado", "login"}


class Handler(BaseHTTPRequestHandler):
    def atender(self):
        try:
            _, ruta, *resto = self.path.split("/")
            id_ = int(resto[0]) if resto else None
            funcion = RUTAS.get((self.command, ruta))
            if not funcion:
                raise FileNotFoundError("Ruta no encontrada")
            usuario = SESIONES.get(self.headers.get("Authorization"))
            if not usuario and ruta not in PUBLICAS:
                raise PermissionError("Sesión no válida, vuelva a entrar")
            datos = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "{}")
            self.responder(200, funcion(usuario, datos, id_) or {})
        except sqlite3.IntegrityError:
            self.responder(400, {"error": "Datos duplicados o inválidos"})
        except (ValueError, PermissionError, FileNotFoundError) as e:
            codigo = 403 if isinstance(e, PermissionError) else 404 if isinstance(e, FileNotFoundError) else 400
            self.responder(codigo, {"error": str(e)})

    do_GET = do_POST = do_PUT = do_DELETE = atender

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
