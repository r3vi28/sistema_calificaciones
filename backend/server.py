import json
import secrets
import sqlite3
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import db
import informes
import logica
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
    s["asignaturas"] = db.q(
        "SELECT sa.*, a.nombre FROM seccion_asignaturas sa JOIN asignaturas a ON a.id = sa.asignatura_id"
        " WHERE sa.seccion_id = ? ORDER BY a.id",
        (id_,),
    )
    encargados = [a["maestro_id"] for a in s["asignaturas"]]
    if u["rol"] != "admin" and u["id"] != s["tutor_id"] and (editar or u["id"] not in encargados):
        raise PermissionError("No tiene acceso a esta sección")
    return s


def listar_secciones(u, d, _):
    """Secciones del año escolar actual, o del indicado en d["anio"] (histórico)."""
    filtro = "" if u["rol"] == "admin" else (
        "AND (tutor_id = :yo OR id IN (SELECT seccion_id FROM seccion_asignaturas WHERE maestro_id = :yo))"
    )
    return db.q(
        f"SELECT * FROM secciones WHERE anio_escolar = COALESCE(:anio, (SELECT anio_escolar FROM centro)) {filtro}"
        " ORDER BY curso, letra",
        {"yo": u["id"], "anio": d.get("anio")},
    )


def listar_anios(u, d, _):
    """Años escolares con secciones, el más reciente primero (incluye el actual)."""
    filas = db.q("SELECT anio_escolar FROM secciones UNION SELECT anio_escolar FROM centro ORDER BY 1 DESC")
    return [f["anio_escolar"] for f in filas]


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
                "UPDATE secciones SET curso = ?, letra = ?, tutor_id = ?, tutor_nombre = ?,"
                " director_nombre = (SELECT nombre FROM usuarios WHERE rol = 'admin' ORDER BY id LIMIT 1) WHERE id = ?",
                (curso, letra, d["tutor_id"], nombres.get(d["tutor_id"]), id_),
            )
        else:
            id_ = con.execute(
                "INSERT INTO secciones (curso, letra, anio_escolar, tutor_id, tutor_nombre, director_nombre)"
                " VALUES (?, ?, (SELECT anio_escolar FROM centro), ?, ?, (SELECT nombre FROM usuarios WHERE rol = 'admin' ORDER BY id LIMIT 1))",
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


def permiso_notas(u, seccion_id, asignatura_id):
    """Para registrar notas: solo la directora o el encargado de la asignatura, y no en años pasados."""
    s = seccion(u, seccion_id)
    a = next((a for a in s["asignaturas"] if a["asignatura_id"] == asignatura_id), None)
    if not a:
        raise FileNotFoundError("La asignatura no corresponde a esta sección")
    if u["rol"] != "admin" and a["maestro_id"] != u["id"]:
        raise PermissionError("Solo el encargado de la asignatura puede registrar sus notas")
    if not db.q("SELECT 1 FROM centro WHERE anio_escolar = ?", (s["anio_escolar"],)):
        raise PermissionError("Las notas de años anteriores no se pueden modificar")
    return s


def areas_seccion(u, s):
    """Áreas (asignaturas con sus notas) de cada estudiante de la sección: {estudiante_id: [área, ...]},
    y las competencias del curso. editable: si el usuario puede registrar esa área."""
    por_estudiante, competencias = {}, []
    for a in s["asignaturas"]:
        datos = calcular(s, a["asignatura_id"])
        competencias = datos["competencias"]
        editable = u["rol"] == "admin" or a["maestro_id"] == u["id"]
        for e in datos["estudiantes"]:
            area = e | {"id": a["asignatura_id"], "asignatura": a["nombre"], "editable": editable}
            por_estudiante.setdefault(e["id"], []).append(area)
    return por_estudiante, competencias


def ver_boletin(u, d, estudiante_id):
    """Todas las áreas de un estudiante y su estado general."""
    filas = db.q("SELECT seccion_id FROM estudiantes WHERE id = ?", (estudiante_id,))
    if not filas:
        raise FileNotFoundError("Estudiante no encontrado")
    areas, competencias = areas_seccion(u, seccion(u, filas[0]["seccion_id"]))
    suyas = areas.get(estudiante_id, [])
    return {"areas": suyas, "competencias": competencias, "estado": logica.estado(suyas)}


def ver_resumen(u, d, seccion_id):
    """Nota final de cada asignatura y estado general de todos los estudiantes de la sección."""
    s = seccion(u, seccion_id)
    areas, _ = areas_seccion(u, s)
    estudiantes = db.q("SELECT id, numero, nombre FROM estudiantes WHERE seccion_id = ? ORDER BY numero", (seccion_id,))
    for e in estudiantes:
        for a in areas.get(e["id"], []):
            e[f"a{a['id']}"] = a["final"]
        e["estado"] = logica.estado(areas.get(e["id"], []))
    asignaturas = [{"id": a["asignatura_id"], "nombre": a["nombre"]} for a in s["asignaturas"]]
    return {"asignaturas": asignaturas, "estudiantes": estudiantes}


def ver_informe(u, d, seccion_id):
    """HTML imprimible. d: periodo (1-4 o final) y, opcional, estudiante. Solo directora o tutor/a."""
    s = seccion(u, seccion_id, editar=True)
    periodo = d.get("periodo", "final")
    if periodo not in ("1", "2", "3", "4", "final"):
        raise ValueError("Periodo inválido")
    areas, competencias = areas_seccion(u, s)
    estudiantes = db.q("SELECT id, numero, nombre, retirado FROM estudiantes WHERE seccion_id = ? ORDER BY numero", (seccion_id,))
    if d.get("estudiante"):
        estudiantes = [e for e in estudiantes if e["id"] == int(d["estudiante"])]
    else:
        estudiantes = [e for e in estudiantes if not e["retirado"]]
    html = informes.generar(ver_centro(u, d, None), s, s["director_nombre"] or "", periodo,
                            competencias, [(e, areas.get(e["id"], [])) for e in estudiantes])
    return {"html": html}


def calcular(s, asignatura_id):
    """Calificaciones de todos los estudiantes de la sección s en una asignatura."""
    seccion_id = s["id"]
    competencias = db.q(
        "SELECT id, codigo, titulo FROM competencias WHERE curso = ? AND activa = 1 ORDER BY codigo", (s["curso"],)
    )
    if not db.q("SELECT 1 FROM centro WHERE anio_escolar = ?", (s["anio_escolar"],)):
        competencias = db.q(
            "SELECT DISTINCT c.id, c.codigo, c.titulo FROM competencias c JOIN notas n ON n.competencia_id = c.id"
            " JOIN estudiantes e ON e.id = n.estudiante_id WHERE e.seccion_id = ? ORDER BY c.codigo",
            (seccion_id,),
        ) or competencias
    estudiantes = db.q("SELECT id, numero, nombre, retirado FROM estudiantes WHERE seccion_id = ? ORDER BY numero", (seccion_id,))
    notas = db.q(
        "SELECT n.* FROM notas n JOIN estudiantes e ON e.id = n.estudiante_id WHERE e.seccion_id = ? AND n.asignatura_id = ?",
        (seccion_id, asignatura_id),
    )
    finales = db.q(
        "SELECT f.* FROM notas_finales f JOIN estudiantes e ON e.id = f.estudiante_id"
        " WHERE e.seccion_id = ? AND f.asignatura_id = ?",
        (seccion_id, asignatura_id),
    )
    for e in estudiantes:
        suyas = {(n["competencia_id"], n["periodo"]): n for n in notas if n["estudiante_id"] == e["id"]}
        e |= logica.area(competencias, suyas, next((f for f in finales if f["estudiante_id"] == e["id"]), {}))
    return {"competencias": competencias, "estudiantes": estudiantes}


def guardar_nota(u, d, _):
    """d: estudiante_id, asignatura_id, campo (nota, rp, rec_final, rec_especial), valor,
    y para nota/rp también competencia_id y periodo."""
    campo, valor = d.get("campo"), d.get("valor")
    if campo not in ("nota", "rp", "rec_final", "rec_especial"):
        raise ValueError("Campo inválido")
    if valor is not None:
        if not str(valor).isdigit() or int(valor) > 100:
            raise ValueError("La calificación debe ser un número entero de 0 a 100")
        valor = int(valor)
    filas = db.q("SELECT seccion_id FROM estudiantes WHERE id = ?", (d.get("estudiante_id"),))
    if not filas:
        raise FileNotFoundError("Estudiante no encontrado")
    s = permiso_notas(u, filas[0]["seccion_id"], d.get("asignatura_id"))
    clave = (d["estudiante_id"], d["asignatura_id"])

    if campo in ("nota", "rp"):
        clave += (d.get("competencia_id"), d.get("periodo"))
        donde = "estudiante_id = ? AND asignatura_id = ? AND competencia_id = ? AND periodo = ?"
        actual = db.q(f"SELECT nota FROM notas WHERE {donde}", clave)
        nota = actual[0]["nota"] if actual else None
        if campo == "rp" and valor is not None and (nota is None or nota >= 65):
            raise ValueError("La recuperación solo aplica si la nota del periodo es menor de 65")
        db.x(
            f"INSERT INTO notas (estudiante_id, asignatura_id, competencia_id, periodo, {campo}) VALUES (?, ?, ?, ?, ?)"
            f" ON CONFLICT (estudiante_id, asignatura_id, competencia_id, periodo) DO UPDATE SET {campo} = excluded.{campo}",
            clave + (valor,),
        )
        if campo == "nota" and (valor is None or valor >= 65):
            db.x(f"UPDATE notas SET rp = NULL WHERE {donde}", clave)
    else:
        e = next(e for e in calcular(s, d["asignatura_id"])["estudiantes"] if e["id"] == d["estudiante_id"])
        if campo == "rec_final" and valor is not None and (e["final"] is None or e["final"] >= 65):
            raise ValueError("La recuperación final solo aplica si la calificación final es menor de 65")
        if campo == "rec_especial" and valor is not None and (e["rec_final"] is None or e["rec_final"] >= 65):
            raise ValueError("La recuperación especial solo aplica si la recuperación final es menor de 65")
        db.x(
            f"INSERT INTO notas_finales (estudiante_id, asignatura_id, {campo}) VALUES (?, ?, ?)"
            f" ON CONFLICT (estudiante_id, asignatura_id) DO UPDATE SET {campo} = excluded.{campo}",
            clave + (valor,),
        )


def listar_competencias(u, d, _):
    solo_admin(u)
    return db.q("SELECT * FROM competencias WHERE activa = 1 ORDER BY curso, codigo")


def guardar_competencia(u, d, id_):
    """Cambia la descripción y el título. Si la competencia tiene notas de años pasados, el título nuevo va en
    una fila nueva y la vieja queda inactiva, para que el histórico conserve el título original."""
    solo_admin(u)
    validar(d, ["titulo"])
    filas = db.q("SELECT * FROM competencias WHERE id = ? AND activa = 1", (id_,))
    if not filas:
        raise FileNotFoundError("Competencia no encontrada")
    c = filas[0]
    with db.conectar() as con:
        con.execute("UPDATE competencias SET descripcion = ? WHERE id = ?", (d.get("descripcion"), id_))
        for curso in range(1, 7) if d.get("todos") else [c["curso"]]:
            fila = con.execute("SELECT id, titulo FROM competencias WHERE curso = ? AND codigo = ? AND activa = 1",
                               (curso, c["codigo"])).fetchone()
            if fila["titulo"] == d["titulo"]:
                continue
            if con.execute(
                "SELECT 1 FROM notas n JOIN estudiantes e ON e.id = n.estudiante_id JOIN secciones s ON s.id = e.seccion_id"
                " WHERE n.competencia_id = ? AND s.anio_escolar = (SELECT anio_escolar FROM centro)", (fila["id"],)
            ).fetchone():
                raise ValueError(f"{c['codigo']} de {curso}° ya tiene calificaciones este año escolar. "
                                 "Cambie el título al iniciar el próximo año escolar.")
            if con.execute("SELECT 1 FROM notas WHERE competencia_id = ?", (fila["id"],)).fetchone():
                con.execute("UPDATE competencias SET activa = 0 WHERE id = ?", (fila["id"],))
                con.execute("INSERT INTO competencias (curso, codigo, titulo, descripcion)"
                            " SELECT curso, codigo, ?, descripcion FROM competencias WHERE id = ?", (d["titulo"], fila["id"]))
            else:
                con.execute("UPDATE competencias SET titulo = ? WHERE id = ?", (d["titulo"], fila["id"]))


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
    ("PUT", "notas"): guardar_nota,
    ("GET", "boletin"): ver_boletin,
    ("GET", "resumen"): ver_resumen,
    ("GET", "informe"): ver_informe,
    ("GET", "anios"): listar_anios,
    ("GET", "competencias"): listar_competencias,
    ("PUT", "competencias"): guardar_competencia,
}
PUBLICAS = {"estado", "login"}


class Handler(BaseHTTPRequestHandler):
    def atender(self):
        try:
            camino, _, consulta = self.path.partition("?")
            _, ruta, *resto = camino.split("/")
            id_ = int(resto[0]) if resto else None
            funcion = RUTAS.get((self.command, ruta))
            if not funcion:
                raise FileNotFoundError("Ruta no encontrada")
            usuario = SESIONES.get(self.headers.get("Authorization"))
            if not usuario and ruta not in PUBLICAS:
                raise PermissionError("Sesión no válida, vuelva a entrar")
            datos = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "{}")
            datos |= {k: v[0] for k, v in parse_qs(consulta).items()}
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
