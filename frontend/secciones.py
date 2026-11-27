import api
import ui

CURSOS = ["1ro", "2do", "3ro", "4to", "5to", "6to"]


def nombre(seccion):
    return f"{CURSOS[seccion['curso'] - 1]} {seccion['letra']}"


def editar(parent, seccion=None):
    """seccion: datos de GET /secciones/<id> para editar, o None para crear."""
    usuarios = ui.intentar(api.llamar, "GET", "/usuarios") or []
    asignaturas = ui.intentar(api.llamar, "GET", "/asignaturas") or []
    nombres = {u["id"]: f"{u['nombre']} ({u['usuario']})" for u in usuarios}
    ids = {v: k for k, v in nombres.items()}
    opciones = [""] + list(nombres.values())
    campos = [("curso", "Curso", CURSOS), ("letra", "Sección (letra)", None), ("tutor", "Tutor/a", opciones)]
    campos += [(f"a{a['id']}", a["nombre"] + (" (solo 4to a 6to)" if a["solo_segundo_ciclo"] else ""), opciones)
               for a in asignaturas]
    datos = {}
    if seccion:
        datos = {"curso": CURSOS[seccion["curso"] - 1], "letra": seccion["letra"], "tutor": nombres.get(seccion["tutor_id"])}
        datos |= {f"a{a['asignatura_id']}": nombres.get(a["maestro_id"]) for a in seccion["asignaturas"]}

    def enviar(v):
        cuerpo = {
            "curso": CURSOS.index(v["curso"]) + 1 if v["curso"] else None,
            "letra": v["letra"],
            "tutor_id": ids.get(v["tutor"]),
            "encargados": {a["id"]: ids.get(v[f"a{a['id']}"]) for a in asignaturas},
        }
        if seccion:
            return api.llamar("PUT", f"/secciones/{seccion['id']}", cuerpo)
        return api.llamar("POST", "/secciones", cuerpo)

    ui.dialogo(parent, "Sección", campos, datos, enviar)
