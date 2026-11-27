import json
import secrets
import sqlite3
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import db
from validar import fecha, validar

HOST, PORT = "127.0.0.1", 8000
SESIONES = {}

CAMPOS_CENTRO = ["nombre", "codigo", "direccion", "telefono", "distrito", "regional", "anio_escolar"]
CAMPOS_USUARIO = [
    "usuario", "rol", "nombre", "telefono", "direccion", "correo", "sexo", "nacionalidad", "fecha_nac",
    "estado_civil", "cedula", "otra_actividad", "otra_actividad_desc", "titulo", "especializacion",
]
CAMPOS_ESTUDIANTE = [
    "nombre", "nacionalidad", "sexo", "fecha_nac", "registrado", "libro", "folio", "parentesco", "direccion",
    "fecha_inscripcion", "retirado", "fecha_retiro", "condicion_final", "padre", "madre", "tutor",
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


def cerrar_sesion(u, d, _):
    for token in [t for t, sesion in SESIONES.items() if sesion is u]:
        del SESIONES[token]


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


def seccion(u, id_, editar=False):
    """Devuelve la sección si el usuario tiene acceso. editar=True: solo admin o tutor."""
    filas = db.q("SELECT * FROM secciones WHERE id = ?", (id_,))
    if not filas:
        raise FileNotFoundError("Sección no encontrada")
    s = filas[0]
    s["asignaturas"] = db.q("SELECT * FROM seccion_asignaturas WHERE seccion_id = ?", (id_,))
    encargados = [a["maestro_id"] for a in s["asignaturas"]]
    if u["rol"] != "admin" and u["id"] != s["tutor_id"] and (editar or u["id"] not in encargados):
        raise PermissionError("No tiene acceso a esta sección")
    return s


def listar_secciones(u, d, _):
    filtro = "" if u["rol"] == "admin" else (
        "AND (tutor_id = :yo OR id IN (SELECT seccion_id FROM seccion_asignaturas WHERE maestro_id = :yo))"
    )
    return db.q(
        f"SELECT * FROM secciones WHERE anio_escolar = (SELECT anio_escolar FROM centro) {filtro} ORDER BY curso, letra",
        {"yo": u["id"]},
    )


def edad(nacimiento):
    n, hoy = fecha(nacimiento), date.today()
    return hoy.year - n.year - ((hoy.month, hoy.day) < (n.month, n.day))


def ver_seccion(u, d, id_):
    s = seccion(u, id_)
    s["estudiantes"] = db.q("SELECT * FROM estudiantes WHERE seccion_id = ? ORDER BY numero", (id_,))
    for e in s["estudiantes"]:
        e["edad"] = edad(e["fecha_nac"])
    return s


def guardar_seccion(u, d, id_):
    solo_admin(u)
    validar(d, ["curso", "letra", "tutor_id"])
    curso, letra = int(d["curso"]), d["letra"].upper()
    asignaturas = db.q("SELECT id, nombre FROM asignaturas WHERE solo_segundo_ciclo = 0 OR ? > 3", (curso,))
    encargados = {int(k): v for k, v in d.get("encargados", {}).items() if v}
    faltan = [a["nombre"] for a in asignaturas if a["id"] not in encargados]
    if faltan:
        raise ValueError("Falta el encargado de: " + ", ".join(faltan))
    nombres = {r["id"]: r["nombre"] for r in db.q("SELECT id, nombre FROM usuarios")}
    with db.conectar() as con:
        if id_:
            con.execute(
                "UPDATE secciones SET curso = ?, letra = ?, tutor_id = ?, tutor_nombre = ? WHERE id = ?",
                (curso, letra, d["tutor_id"], nombres.get(d["tutor_id"]), id_),
            )
        else:
            id_ = con.execute(
                "INSERT INTO secciones (curso, letra, anio_escolar, tutor_id, tutor_nombre)"
                " VALUES (?, ?, (SELECT anio_escolar FROM centro), ?, ?)",
                (curso, letra, d["tutor_id"], nombres.get(d["tutor_id"])),
            ).lastrowid
        con.execute("DELETE FROM seccion_asignaturas WHERE seccion_id = ?", (id_,))
        con.executemany(
            "INSERT INTO seccion_asignaturas (seccion_id, asignatura_id, maestro_id, maestro_nombre) VALUES (?, ?, ?, ?)",
            [(id_, a["id"], encargados[a["id"]], nombres.get(encargados[a["id"]])) for a in asignaturas],
        )


def borrar_seccion(u, d, id_):
    solo_admin(u)
    db.x("DELETE FROM secciones WHERE id = ?", (id_,))


def acceso_estudiante(u, d, id_):
    if id_:
        filas = db.q("SELECT seccion_id FROM estudiantes WHERE id = ?", (id_,))
        d["seccion_id"] = filas[0]["seccion_id"] if filas else None
    seccion(u, d.get("seccion_id"), editar=True)


def guardar_estudiante(u, d, id_):
    acceso_estudiante(u, d, id_)
    obligatorios = ["nombre", "sexo", "fecha_nac", "fecha_inscripcion"]
    obligatorios += ["libro", "folio"] if d.get("registrado") else []
    obligatorios += ["fecha_retiro"] if d.get("retirado") else []
    validar(d, obligatorios)
    if d.get("retirado") and fecha(d["fecha_retiro"]) < fecha(d["fecha_inscripcion"]):
        raise ValueError("La fecha de retiro no puede ser anterior a la de inscripción")
    valores = [d.get(c) for c in CAMPOS_ESTUDIANTE]
    if id_:
        db.x(f"UPDATE estudiantes SET {', '.join(c + ' = ?' for c in CAMPOS_ESTUDIANTE)} WHERE id = ?", valores + [id_])
    else:
        db.x(
            f"INSERT INTO estudiantes (seccion_id, numero, {', '.join(CAMPOS_ESTUDIANTE)}) VALUES"
            f" (?, (SELECT COALESCE(MAX(numero), 0) + 1 FROM estudiantes WHERE seccion_id = ?){', ?' * len(CAMPOS_ESTUDIANTE)})",
            [d["seccion_id"], d["seccion_id"]] + valores,
        )


def borrar_estudiante(u, d, id_):
    acceso_estudiante(u, d, id_)
    db.x("DELETE FROM estudiantes WHERE id = ?", (id_,))


RUTAS = {
    ("GET", "estado"): lambda u, d, _: {"ok": True},
    ("POST", "login"): login,
    ("DELETE", "sesion"): cerrar_sesion,
    ("GET", "centro"): ver_centro,
    ("PUT", "centro"): guardar_centro,
    ("GET", "usuarios"): listar_usuarios,
    ("POST", "usuarios"): guardar_usuario,
    ("PUT", "usuarios"): guardar_usuario,
    ("DELETE", "usuarios"): borrar_usuario,
    ("PUT", "clave"): cambiar_clave,
    ("GET", "asignaturas"): lambda u, d, _: db.q("SELECT * FROM asignaturas ORDER BY id"),
    ("GET", "secciones"): lambda u, d, id_: ver_seccion(u, d, id_) if id_ else listar_secciones(u, d, id_),
    ("POST", "secciones"): guardar_seccion,
    ("PUT", "secciones"): guardar_seccion,
    ("DELETE", "secciones"): borrar_seccion,
    ("POST", "estudiantes"): guardar_estudiante,
    ("PUT", "estudiantes"): guardar_estudiante,
    ("DELETE", "estudiantes"): borrar_estudiante,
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
