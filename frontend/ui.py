import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk


def form(parent, campos, datos=None):
    """campos: lista de (clave, etiqueta, tipo).
    tipo: None = texto, "*" = clave oculta, lista = opciones, tupla = casilla que habilita los campos de la tupla."""
    datos = datos or {}
    variables, widgets = {}, {}
    for fila, (clave, etiqueta, tipo) in enumerate(campos):
        ttk.Label(parent, text=etiqueta).grid(row=fila, column=0, sticky="e", padx=8, pady=4)
        if isinstance(tipo, tuple):
            v = tk.IntVar(value=datos.get(clave) or 0)
            w = ttk.Checkbutton(parent, variable=v)
        else:
            v = tk.StringVar(value=datos.get(clave) or "")
            if isinstance(tipo, list):
                w = ttk.Combobox(parent, textvariable=v, values=tipo, state="readonly", width=37)
            else:
                w = ttk.Entry(parent, textvariable=v, width=40, show=tipo or "")
        w.grid(row=fila, column=1, sticky="w", padx=8, pady=4)
        variables[clave], widgets[clave] = v, w
    for clave, _, tipo in campos:
        if isinstance(tipo, tuple):
            def cambiar(v=variables[clave], dependientes=tipo):
                for d in dependientes:
                    widgets[d]["state"] = "normal" if v.get() else "disabled"
                    if not v.get():
                        variables[d].set("")
            widgets[clave]["command"] = cambiar
            cambiar()
    return variables


def valores(variables):
    return {k: v.get().strip() if isinstance(v, tk.StringVar) else v.get() for k, v in variables.items()}


def tabla(parent, columnas):
    """columnas: lista de (clave, título)."""
    t = ttk.Treeview(parent, show="headings", bootstyle="primary")
    poner_columnas(t, columnas)
    t.filas = {}
    return t


def poner_columnas(t, columnas):
    t["columns"] = [c for c, _ in columnas]
    for c, titulo in columnas:
        t.heading(c, text=titulo)


def formato(valor):
    """Texto para mostrar un valor: vacío si no hay, dos decimales si es un promedio."""
    if valor is None:
        return ""
    return f"{valor:.2f}" if isinstance(valor, float) else str(valor)


def maximizar(ventana):
    try:
        ventana.state("zoomed")  # Windows
    except tk.TclError:
        ventana.attributes("-zoomed", True)  # Linux


def llenar(t, filas):
    t.delete(*t.get_children())
    t.filas = {str(f["id"]): f for f in filas}
    for f in filas:
        t.insert("", "end", iid=f["id"], values=[formato(f.get(c)) for c in t["columns"]])


def celda(t, event):
    """Fila (datos) y clave de columna donde se hizo clic, o (None, None)."""
    fila, columna = t.identify_row(event.y), t.identify_column(event.x)
    if not fila or not columna:
        return None, None
    return t.filas[fila], t["columns"][int(columna[1:]) - 1]


def selectores(parent, lista):
    """Fila de listas desplegables. lista: (clave, etiqueta, ancho). Devuelve (variables, combos)."""
    marco = ttk.Frame(parent)
    marco.pack(fill="x")
    variables, combos = {}, {}
    for clave, texto, ancho in lista:
        ttk.Label(marco, text=texto).pack(side="left", padx=(10, 2))
        variables[clave] = tk.StringVar()
        combos[clave] = ttk.Combobox(marco, textvariable=variables[clave], state="readonly", width=ancho)
        combos[clave].pack(side="left")
    return variables, combos


def seleccionado(t):
    sel = t.selection()
    if not sel:
        messagebox.showwarning("Aviso", "Seleccione una fila de la tabla")
    return t.filas[sel[0]] if sel else None


def botones(parent, acciones):
    """El primer botón es el principal; los que empiezan con "Borrar" van en rojo."""
    marco = ttk.Frame(parent)
    marco.pack(fill="x", pady=(0, 8))
    for i, (texto, comando) in enumerate(acciones):
        estilo = "danger-outline" if texto.startswith("Borrar") else "primary" if i == 0 else "primary-outline"
        ttk.Button(marco, text=texto, command=comando, bootstyle=estilo).pack(side="left", padx=(0, 6))
    return marco


def intentar(funcion, *args, parent=None):
    try:
        return funcion(*args)
    except ValueError as e:
        messagebox.showerror("Error", str(e), parent=parent)


def dialogo(parent, titulo, campos, datos, enviar):
    """Formulario en ventana modal. Devuelve los valores guardados, o {} si se cerró sin guardar."""
    ventana = tk.Toplevel(parent)
    ventana.title(titulo)
    maximizar(ventana)
    marco = ttk.Frame(ventana, padding=20)
    marco.pack(expand=True)
    ttk.Label(marco, text=titulo, font=("", 14, "bold"), bootstyle="primary").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
    contenido = ttk.Frame(marco)
    contenido.grid(row=1, column=0, columnspan=2)
    variables = form(contenido, campos, datos)
    ventana.wait_visibility()
    ventana.grab_set()
    guardado = {}

    def guardar():
        v = valores(variables)
        if intentar(enviar, v, parent=ventana) is not None:
            guardado.update(v)
            ventana.destroy()

    ttk.Button(marco, text="Cancelar", command=ventana.destroy, bootstyle="secondary-outline").grid(row=2, column=0, sticky="e", padx=5, pady=(15, 0))
    ttk.Button(marco, text="Guardar", command=guardar, bootstyle="success").grid(row=2, column=1, sticky="w", padx=5, pady=(15, 0))
    ventana.wait_window()
    return guardado
