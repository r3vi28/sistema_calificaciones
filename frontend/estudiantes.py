import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk

import api
import secciones
import ui

CAMPOS = [
    ("nombre", "Nombre y apellido", None),
    ("nacionalidad", "Nacionalidad", None),
    ("sexo", "Sexo", ["Masculino", "Femenino"]),
    ("fecha_nac", "Fecha de nacimiento (dd/mm/aaaa)", None),
    ("registrado", "Registrado (acta de nacimiento)", ("libro", "folio")),
    ("libro", "Libro", None),
    ("folio", "Folio", None),
    ("parentesco", "Parentesco de la persona con quien vive", None),
    ("direccion", "Dirección", None),
    ("fecha_inscripcion", "Fecha de inscripción (dd/mm/aaaa)", None),
    ("retirado", "Retirado", ("fecha_retiro",)),
    ("fecha_retiro", "Fecha de retiro (dd/mm/aaaa)", None),
    ("condicion_final", "Condición final", ["", "Promovido/a", "Aplazado/a", "Repitente", "Reentrante"]),
    ("padre", "Nombre del padre", None),
    ("madre", "Nombre de la madre", None),
    ("tutor", "Nombre del tutor (si aplica)", None),
]
COLUMNAS = [("numero", "No."), ("nombre", "Nombre y apellido"), ("sexo", "Sexo"), ("edad", "Edad"),
            ("fecha_nac", "Nacimiento"), ("condicion_final", "Condición final"), ("estado", "Estado")]


def crear(parent, yo):
    marco = ttk.Frame(parent, padding=5)
    arriba = ttk.Frame(marco)
    arriba.pack(fill="x", pady=(0, 10))
    ttk.Label(arriba, text="Sección:").pack(side="left")
    elegida = tk.StringVar()
    combo = ttk.Combobox(arriba, textvariable=elegida, state="readonly", width=45)
    combo.pack(side="left", padx=5)
    tabla = ui.tabla(marco, COLUMNAS)
    lista = {}  # texto del combo -> id de la sección
    actual = {}  # datos de la sección elegida

    def cargar_secciones():
        lista.clear()
        for s in ui.intentar(api.llamar, "GET", "/secciones") or []:
            lista[f"{secciones.nombre(s)} - Tutor/a: {s['tutor_nombre']}"] = s["id"]
        combo["values"] = list(lista)
        if elegida.get() not in lista:
            elegida.set(next(iter(lista), ""))
        cargar_estudiantes()

    def cargar_estudiantes(event=None):
        actual.clear()
        if elegida.get():
            actual.update(ui.intentar(api.llamar, "GET", f"/secciones/{lista[elegida.get()]}") or {})
        for e in actual.get("estudiantes", []):
            e["estado"] = "Retirado" if e["retirado"] else "Activo"
        ui.llenar(tabla, actual.get("estudiantes", []))

    def con_seccion():
        if not actual:
            messagebox.showwarning("Aviso", "Primero elija o cree una sección")
        return bool(actual)

    def editar_estudiante(datos):
        id_ = datos.get("id")
        ruta = f"/estudiantes/{id_}" if id_ else "/estudiantes"
        ui.dialogo(marco, "Estudiante", CAMPOS, datos,
                   lambda v: api.llamar("PUT" if id_ else "POST", ruta, v | {"seccion_id": actual["id"]}))
        cargar_estudiantes()

    def nuevo():
        if con_seccion():
            editar_estudiante({})

    def modificar():
        if e := ui.seleccionado(tabla):
            editar_estudiante(e)

    def borrar():
        if (e := ui.seleccionado(tabla)) and messagebox.askyesno("Confirmar", f"¿Borrar a {e['nombre']}?"):
            ui.intentar(api.llamar, "DELETE", f"/estudiantes/{e['id']}")
            cargar_estudiantes()

    def nueva_seccion():
        secciones.editar(marco)
        cargar_secciones()

    def editar_seccion():
        if con_seccion():
            secciones.editar(marco, actual)
            cargar_secciones()

    def borrar_seccion():
        if con_seccion() and messagebox.askyesno(
                "Confirmar", f"¿Borrar la sección {secciones.nombre(actual)} con todos sus estudiantes y notas?"):
            ui.intentar(api.llamar, "DELETE", f"/secciones/{actual['id']}")
            elegida.set("")
            cargar_secciones()

    if yo["rol"] == "admin":
        for texto, comando in (("Borrar sección", borrar_seccion), ("Editar sección", editar_seccion),
                               ("Nueva sección", nueva_seccion)):
            estilo = "danger-outline" if texto.startswith("Borrar") else "secondary-outline"
            ttk.Button(arriba, text=texto, command=comando, bootstyle=estilo).pack(side="right", padx=3)
    ui.botones(marco, [("Nuevo estudiante", nuevo), ("Editar", modificar), ("Borrar", borrar)])
    tabla.pack(fill="both", expand=True)
    tabla.bind("<Double-1>", lambda e: modificar())
    combo.bind("<<ComboboxSelected>>", cargar_estudiantes)
    cargar_secciones()
    return marco
