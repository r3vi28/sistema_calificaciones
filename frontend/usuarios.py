from tkinter import messagebox, ttk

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
COLUMNAS = ("usuario", "nombre", "rol", "cedula", "telefono", "correo")


def editar(parent, datos):
    id_ = datos.get("id")
    ruta = f"/usuarios/{id_}" if id_ else "/usuarios"
    return ui.dialogo(parent, "Usuario", CAMPOS, datos, lambda v: api.llamar("PUT" if id_ else "POST", ruta, v))


def crear(parent):
    marco = ttk.Frame(parent, padding=5)
    tabla = ttk.Treeview(marco, columns=COLUMNAS, show="headings")
    for c in COLUMNAS:
        tabla.heading(c, text=c.capitalize())
    usuarios = {}

    def cargar():
        tabla.delete(*tabla.get_children())
        for u in ui.intentar(api.llamar, "GET", "/usuarios") or []:
            usuarios[str(u["id"])] = u
            tabla.insert("", "end", iid=u["id"], values=[u[c] or "" for c in COLUMNAS])

    def seleccionado():
        sel = tabla.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Seleccione un usuario")
        return usuarios[sel[0]] if sel else None

    def nuevo():
        editar(marco, {"rol": "maestro"})
        cargar()

    def modificar():
        if u := seleccionado():
            editar(marco, u)
            cargar()

    def borrar():
        if (u := seleccionado()) and messagebox.askyesno("Confirmar", f"¿Borrar a {u['nombre']}?"):
            ui.intentar(api.llamar, "DELETE", f"/usuarios/{u['id']}")
            cargar()

    botones = ttk.Frame(marco)
    botones.pack(fill="x")
    for texto, comando in (("Nuevo", nuevo), ("Editar", modificar), ("Borrar", borrar)):
        ttk.Button(botones, text=texto, command=comando).pack(side="left", padx=2, pady=5)
    tabla.pack(fill="both", expand=True)
    tabla.bind("<Double-1>", lambda e: modificar())
    cargar()
    return marco
