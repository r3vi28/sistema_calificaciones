import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk

import api
import secciones
import ui

CORTOS = {"Lengua Española": "Lengua", "Matemática": "Matemática", "Ciencias Sociales": "C. Sociales",
          "Ciencias de la Naturaleza": "C. Naturaleza", "Lenguas Extranjeras (Inglés)": "Inglés",
          "Educación Física": "Ed. Física", "Formación Integral Humana y Religiosa": "FIHR",
          "Educación Artística": "Ed. Artística"}
PERIODOS = [("1", "agosto - octubre"), ("2", "noviembre - enero"), ("3", "febrero - marzo"), ("4", "abril - junio")]
ORDEN = {"nota": 0, "rp": 1, "rec_final": 2, "rec_especial": 3}  # las RP y recuperaciones dependen de lo anterior


def partes(clave, competencias):
    """Datos para el servidor según la celda: C1_P2, C1_RP2, rec_final o rec_especial."""
    if clave in ("rec_final", "rec_especial"):
        return {"campo": clave}
    codigo, celda = clave.split("_")
    return {"campo": "rp" if celda.startswith("RP") else "nota", "periodo": int(celda[-1]),
            "competencia_id": next(c["id"] for c in competencias if c["codigo"] == codigo)}


def calificar(parent, estudiante_id, nombre):
    """Ventana con todas las asignaturas del estudiante, una pestaña por periodo y otra para el final.
    Las asignaturas de otros maestros quedan desactivadas."""
    datos = ui.intentar(api.llamar, "GET", f"/boletin/{estudiante_id}")
    if not datos:
        return
    competencias, areas = datos["competencias"], datos["areas"]
    ventana = tk.Toplevel(parent)
    ventana.title(f"Calificaciones - {nombre}")
    ui.maximizar(ventana)
    ttk.Label(ventana, text=nombre, font=("", 14, "bold"), bootstyle="primary").pack(anchor="w", padx=15, pady=(15, 0))
    ttk.Label(ventana, text=f"Estado general: {datos['estado']}   ·   Las asignaturas de otros maestros aparecen desactivadas.",
              bootstyle="secondary").pack(anchor="w", padx=15)
    pestanas = ttk.Notebook(ventana, padding=10)
    pestanas.pack(fill="both", expand=True, padx=5)
    celdas = []  # [área, clave, variable, valor original]

    def hoja(titulo, encabezados):
        """Pestaña con una fila de títulos y el nombre de cada asignatura en la primera columna."""
        marco = ttk.Frame(pestanas, padding=10)
        pestanas.add(marco, text=titulo)
        for columna, texto_ in enumerate(["Asignatura"] + encabezados):
            ttk.Label(marco, text=texto_, font=("", 10, "bold")).grid(row=0, column=columna, padx=6, pady=(0, 6))
        for fila, a in enumerate(areas, 1):
            ttk.Label(marco, text=a["asignatura"], width=36,
                      bootstyle="primary" if a["editable"] else "secondary").grid(row=fila, column=0, sticky="w", pady=3)
        return marco

    def entrada(marco, fila, columna, area, clave):
        v = tk.StringVar(value=ui.formato(area.get(clave)))
        ttk.Entry(marco, textvariable=v, width=6, justify="center",
                  state="normal" if area["editable"] else "disabled").grid(row=fila, column=columna, padx=6, pady=3)
        celdas.append([area, clave, v, v.get()])

    for p, meses in PERIODOS:
        marco = hoja(f"P{p} ({meses})", [t for c in competencias for t in (c["codigo"], f"RP{p}")])
        for fila, a in enumerate(areas, 1):
            for i, c in enumerate(competencias):
                entrada(marco, fila, 1 + 2 * i, a, f"{c['codigo']}_P{p}")
                entrada(marco, fila, 2 + 2 * i, a, f"{c['codigo']}_RP{p}")

    marco = hoja("Final", [c["codigo"] for c in competencias] + ["Final", "Nivel", "Rec. final", "Rec. especial", "Situación"])
    n = len(competencias)
    for fila, a in enumerate(areas, 1):
        for i, valor in enumerate([a[c["codigo"]] for c in competencias] + [a["final"], a["rango"]]):
            ttk.Label(marco, text=ui.formato(valor)).grid(row=fila, column=1 + i, padx=6)
        entrada(marco, fila, n + 3, a, "rec_final")
        entrada(marco, fila, n + 4, a, "rec_especial")
        ttk.Label(marco, text=a["situacion"]).grid(row=fila, column=n + 5, sticky="w", padx=6)

    def guardar():
        cambios = [c for c in celdas if c[2].get().strip() != c[3]]
        cambios.sort(key=lambda c: ORDEN[partes(c[1], competencias)["campo"]])
        for c in cambios:
            area, clave, v, _ = c
            cuerpo = {"estudiante_id": estudiante_id, "asignatura_id": area["id"], "valor": v.get().strip() or None}
            try:
                api.llamar("PUT", "/notas", cuerpo | partes(clave, competencias))
            except ValueError as e:
                return messagebox.showerror("Error", f"{area['asignatura']}, {clave.replace('_', ' ')}: {e}", parent=ventana)
            c[3] = v.get().strip()
        ventana.destroy()

    botones = ttk.Frame(ventana, padding=(15, 0, 15, 15))
    botones.pack(fill="x")
    ttk.Button(botones, text="Guardar", command=guardar, bootstyle="success").pack(side="right", padx=5)
    ttk.Button(botones, text="Cancelar", command=ventana.destroy, bootstyle="secondary-outline").pack(side="right")
    ventana.wait_visibility()
    ventana.grab_set()
    ventana.wait_window()


def crear(parent, yo):
    marco = ttk.Frame(parent, padding=5)
    elegido, combos = ui.selectores(marco, [("seccion", "Sección:", 10)])
    ttk.Label(marco, text="Doble clic en un estudiante para registrar sus calificaciones.",
              bootstyle="secondary").pack(anchor="w", pady=(12, 0))
    tabla = ui.tabla(marco, [])
    tabla.pack(fill="both", expand=True, pady=5)
    lista_secciones = {}

    def cargar_secciones():
        lista_secciones.clear()
        for s in ui.intentar(api.llamar, "GET", "/secciones") or []:
            lista_secciones[secciones.nombre(s)] = s["id"]
        combos["seccion"]["values"] = list(lista_secciones)

    def cargar(event=None):
        datos = {}
        if elegido["seccion"].get():
            datos = ui.intentar(api.llamar, "GET", f"/resumen/{lista_secciones[elegido['seccion'].get()]}") or {}
        asignaturas = [(f"a{a['id']}", CORTOS.get(a["nombre"], a["nombre"])) for a in datos.get("asignaturas", [])]
        ui.poner_columnas(tabla, [("numero", "No."), ("nombre", "Nombre y apellido")] + asignaturas + [("estado", "Estado")])
        for c in tabla["columns"]:
            ancho = {"nombre": 220, "estado": 170}.get(c, 85)
            tabla.column(c, width=ancho, anchor="w" if c in ("nombre", "estado") else "center")
        ui.llenar(tabla, datos.get("estudiantes", []))

    def abrir(event):
        if (e := ui.celda(tabla, event)[0]):
            calificar(marco, e["id"], e["nombre"])
            cargar()

    combos["seccion"]["postcommand"] = cargar_secciones  # recarga al abrir la lista (por si se creó otra sección)
    combos["seccion"].bind("<<ComboboxSelected>>", cargar)
    tabla.bind("<Double-1>", abrir)
    marco.bind("<Map>", cargar)  # recarga al volver a esta pestaña
    cargar_secciones()
    return marco
