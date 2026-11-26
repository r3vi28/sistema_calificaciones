import api
import ui

CAMPOS = [
    ("nombre", "Nombre del centro", None),
    ("codigo", "Código", None),
    ("direccion", "Dirección", None),
    ("telefono", "Teléfono (10 dígitos)", None),
    ("distrito", "Distrito educativo", None),
    ("regional", "Regional", None),
    ("anio_escolar", "Año escolar (2026-2027)", None),
]


def abrir(parent):
    datos = ui.intentar(api.llamar, "GET", "/centro")
    ui.dialogo(parent, "Datos del centro", CAMPOS, datos, lambda v: api.llamar("PUT", "/centro", v))
