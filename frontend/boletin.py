import tempfile
import webbrowser
from pathlib import Path
from tkinter import messagebox

import ttkbootstrap as ttk

import api
import secciones
import ui
from calificaciones import PERIODOS

COLORES = {"Promovido/a": "success", "Aplazado/a": "danger", "Pendiente de recuperación": "warning", "En curso": "info"}
TITULOS = {f"P{p}": f"Periodo {p} ({meses})" for p, meses in PERIODOS} | {"Final": "Calificación final"}
COLUMNAS_PERIODO = [("promedio", "Promedio del periodo"), ("nota", "Calificación"), ("rp", "Recuperación")]
COLUMNAS_FINAL = [("final", "Promedio / Final"), ("rango", "Nivel"), ("rec_final", "Rec. final"),
                  ("rec_especial", "Rec. especial"), ("situacion", "Situación")]


def crear(parent, yo):
    marco = ttk.Frame(parent, padding=5)
    elegido, combos = ui.selectores(marco, [("anio", "Año escolar:", 10), ("seccion", "Sección:", 10),
                                            ("estudiante", "Estudiante:", 40), ("vista", "Ver:", 8)])
    combos["anio"]["values"] = ui.intentar(api.llamar, "GET", "/anios") or []
    elegido["anio"].set(next(iter(combos["anio"]["values"]), ""))
    combos["vista"]["values"] = list(TITULOS)
    elegido["vista"].set("Final")
    botones = ttk.Frame(marco)
    botones.pack(fill="x", pady=(10, 0))
    ttk.Label(marco, text="Los informes se imprimen según lo elegido en \"Ver\": P1 a P4 = informe parcial, Final = informe final.",
              bootstyle="secondary").pack(anchor="w", pady=(10, 0))
    estado = ttk.Label(marco, font=("", 14, "bold"))
    estado.pack(anchor="w", pady=(4, 4))
    titulo = ttk.Label(marco, font=("", 12, "bold"), bootstyle="primary")
    titulo.pack(anchor="w")
    tabla = ttk.Treeview(marco, show="tree headings", bootstyle="primary")
    tabla.heading("#0", text="Asignatura / Competencia")
    tabla.column("#0", width=430)
    tabla.tag_configure("area", font=("", 10, "bold"))
    tabla.pack(fill="both", expand=True, pady=5)
    lista_secciones, lista_estudiantes, datos = {}, {}, {}

    def cargar_secciones():
        lista_secciones.clear()
        for s in ui.intentar(api.llamar, "GET", f"/secciones?anio={elegido['anio'].get()}") or []:
            if yo["rol"] == "admin" or s["tutor_id"] == yo["id"]:
                lista_secciones[secciones.nombre(s)] = s["id"]
        combos["seccion"]["values"] = list(lista_secciones)

    def cargar_estudiantes(event=None):
        lista_estudiantes.clear()
        s = ui.intentar(api.llamar, "GET", f"/secciones/{lista_secciones[elegido['seccion'].get()]}") or {}
        for e in s.get("estudiantes", []):
            lista_estudiantes[f"{e['numero']}. {e['nombre']}"] = e["id"]
        combos["estudiante"]["values"] = list(lista_estudiantes)
        elegido["estudiante"].set(next(iter(lista_estudiantes), ""))
        cargar_boletin()

    def cargar_boletin(event=None):
        datos.clear()
        if elegido["estudiante"].get():
            datos.update(ui.intentar(api.llamar, "GET", f"/boletin/{lista_estudiantes[elegido['estudiante'].get()]}") or {})
        estado.configure(text=f"Estado general: {datos['estado']}" if datos else "",
                         bootstyle=COLORES.get(datos.get("estado"), "secondary"))
        ver()

    def ver(event=None):
        vista = elegido["vista"].get()
        titulo["text"] = TITULOS[vista]
        columnas = COLUMNAS_FINAL if vista == "Final" else COLUMNAS_PERIODO
        ui.poner_columnas(tabla, columnas)
        for c, _ in columnas:
            tabla.column(c, width=120, anchor="center")
        tabla.delete(*tabla.get_children())
        for a in datos.get("areas", []):
            valores = [ui.formato(a.get(c)) for c, _ in columnas] if vista == "Final" else [ui.formato(a[vista])]
            area = tabla.insert("", "end", text=a["asignatura"], values=valores, tags=("area",))
            for c in datos["competencias"]:
                if vista == "Final":
                    valores = [ui.formato(a[c["codigo"]])]
                else:
                    valores = ["", ui.formato(a[f"{c['codigo']}_{vista}"]), ui.formato(a[f"{c['codigo']}_R{vista}"])]
                tabla.insert(area, "end", text=f"{c['codigo']}  {c['titulo']}", values=valores)

    def imprimir(todos):
        if not elegido["estudiante"].get():
            return messagebox.showwarning("Aviso", "Primero elija una sección y un estudiante")
        vista = elegido["vista"].get()
        consulta = "periodo=" + ("final" if vista == "Final" else vista[1:])
        if not todos:
            consulta += f"&estudiante={lista_estudiantes[elegido['estudiante'].get()]}"
        if r := ui.intentar(api.llamar, "GET", f"/informe/{lista_secciones[elegido['seccion'].get()]}?{consulta}"):
            with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as archivo:
                archivo.write(r["html"])
            webbrowser.open(Path(archivo.name).as_uri())

    ui.botones(botones, [("Imprimir informe del estudiante", lambda: imprimir(False)),
                         ("Imprimir informes de toda la sección", lambda: imprimir(True))])
    combos["seccion"]["postcommand"] = cargar_secciones  # recarga al abrir la lista
    def cambiar_anio(event=None):
        for clave in ("seccion", "estudiante"):
            elegido[clave].set("")
            combos[clave]["values"] = []
        cargar_secciones()
        cargar_boletin()

    combos["anio"].bind("<<ComboboxSelected>>", cambiar_anio)
    combos["seccion"].bind("<<ComboboxSelected>>", cargar_estudiantes)
    combos["estudiante"].bind("<<ComboboxSelected>>", cargar_boletin)
    combos["vista"].bind("<<ComboboxSelected>>", ver)
    marco.bind("<Map>", cargar_boletin)  # recarga al volver a esta pestaña
    cargar_secciones()
    return marco
