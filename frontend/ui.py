import tkinter as tk
from tkinter import messagebox, ttk


def form(parent, campos, datos=None):
    """campos: lista de (clave, etiqueta, tipo).
    tipo: None = texto, "*" = clave oculta, lista = opciones, tupla = casilla que habilita los campos de la tupla."""
    datos = datos or {}
    variables, widgets = {}, {}
    for fila, (clave, etiqueta, tipo) in enumerate(campos):
        ttk.Label(parent, text=etiqueta).grid(row=fila, column=0, sticky="e", padx=5, pady=2)
        if isinstance(tipo, tuple):
            v = tk.IntVar(value=datos.get(clave) or 0)
            w = ttk.Checkbutton(parent, variable=v)
        else:
            v = tk.StringVar(value=datos.get(clave) or "")
            if isinstance(tipo, list):
                w = ttk.Combobox(parent, textvariable=v, values=tipo, state="readonly", width=37)
            else:
                w = ttk.Entry(parent, textvariable=v, width=40, show=tipo or "")
        w.grid(row=fila, column=1, sticky="w", padx=5, pady=2)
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


def intentar(funcion, *args, parent=None):
    try:
        return funcion(*args)
    except ValueError as e:
        messagebox.showerror("Error", str(e), parent=parent)


def dialogo(parent, titulo, campos, datos, enviar):
    """Formulario en ventana modal. Devuelve los valores guardados, o {} si se cerró sin guardar."""
    ventana = tk.Toplevel(parent)
    ventana.title(titulo)
    variables = form(ventana, campos, datos)
    ventana.wait_visibility()
    ventana.grab_set()
    guardado = {}

    def guardar():
        v = valores(variables)
        if intentar(enviar, v, parent=ventana) is not None:
            guardado.update(v)
            ventana.destroy()

    ttk.Button(ventana, text="Guardar", command=guardar).grid(row=len(campos), column=1, sticky="w", padx=5, pady=10)
    ventana.wait_window()
    return guardado
