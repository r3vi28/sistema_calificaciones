from tkinter import messagebox

import ttkbootstrap as ttk

import api
import ui

CAMPOS = [
    ("usuario", "Usuario", None),
    ("clave", "Clave (en blanco = no cambiar)", "*"),
    ("rol", "Rol", ["admin", "maestro"]),
    ("nombre", "Nombre y apellido", None),
    ("cedula", "Cédula (000-0000000-0)", None),
    ("telefono", "Teléfono (10 dígitos)", None),
    ("direccion", "Dirección", None),
    ("correo", "Correo electrónico", None),
    ("sexo", "Sexo", ["Masculino", "Femenino"]),
    ("nacionalidad", "Nacionalidad", None),
    ("fecha_nac", "Fecha de nacimiento (dd/mm/aaaa)", None),
    ("estado_civil", "Estado civil", ["Soltero/a", "Casado/a", "Divorciado/a", "Viudo/a", "Unión libre"]),
    ("otra_actividad", "Labora en actividad distinta a la docencia", ("otra_actividad_desc",)),
    ("otra_actividad_desc", "Especifique", None),
    ("titulo", "Título alcanzado", None),
    ("especializacion", "Área de especialización", None),
]
COLUMNAS = [("usuario", "Usuario"), ("nombre", "Nombre"), ("rol", "Rol"), ("cedula", "Cédula"),
            ("telefono", "Teléfono"), ("correo", "Correo")]


def editar(parent, datos):
    id_ = datos.get("id")
    ruta = f"/usuarios/{id_}" if id_ else "/usuarios"
    return ui.dialogo(parent, "Usuario", CAMPOS, datos, lambda v: api.llamar("PUT" if id_ else "POST", ruta, v))


def crear(parent):
    marco = ttk.Frame(parent, padding=5)
    tabla = ui.tabla(marco, COLUMNAS)

    def cargar():
        ui.llenar(tabla, ui.intentar(api.llamar, "GET", "/usuarios") or [])

    def nuevo():
        editar(marco, {"rol": "maestro"})
        cargar()

    def modificar():
        if u := ui.seleccionado(tabla):
            editar(marco, u)
            cargar()

    def borrar():
        if (u := ui.seleccionado(tabla)) and messagebox.askyesno("Confirmar", f"¿Borrar a {u['nombre']}?"):
            ui.intentar(api.llamar, "DELETE", f"/usuarios/{u['id']}")
            cargar()

    ui.botones(marco, [("Nuevo", nuevo), ("Editar", modificar), ("Borrar", borrar)])
    tabla.pack(fill="both", expand=True)
    tabla.bind("<Double-1>", lambda e: modificar())
    cargar()
    return marco
