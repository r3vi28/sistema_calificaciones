import ttkbootstrap as ttk

import api
import ui
from secciones import CURSOS

CAMPOS = [
    ("titulo", "Título", None),
    ("descripcion", "Descripción (opcional)", None),
    ("todos", "Aplicar el título a todos los cursos", ()),
]
COLUMNAS = [("curso", "Curso"), ("codigo", "Código"), ("titulo", "Título"), ("descripcion", "Descripción")]


def crear(parent):
    marco = ttk.Frame(parent, padding=5)
    ttk.Label(marco, text="Cambie los títulos al iniciar un año escolar nuevo, antes de registrar calificaciones. "
                          "Los informes de años pasados conservan el título que tenían.",
              bootstyle="secondary").pack(anchor="w", pady=(0, 8))
    tabla = ui.tabla(marco, COLUMNAS)
    for c, ancho in (("curso", 70), ("codigo", 70), ("titulo", 500), ("descripcion", 400)):
        tabla.column(c, width=ancho, anchor="w")

    def cargar(event=None):
        filas = ui.intentar(api.llamar, "GET", "/competencias") or []
        for f in filas:
            f["curso"] = CURSOS[f["curso"] - 1]
        ui.llenar(tabla, filas)

    def editar():
        if c := ui.seleccionado(tabla):
            ui.dialogo(marco, f"Competencia {c['codigo']} de {c['curso']}", CAMPOS, c,
                       lambda v: api.llamar("PUT", f"/competencias/{c['id']}", v))
            cargar()

    ui.botones(marco, [("Editar", editar)])
    tabla.pack(fill="both", expand=True)
    tabla.bind("<Double-1>", lambda e: editar())
    cargar()
    return marco
