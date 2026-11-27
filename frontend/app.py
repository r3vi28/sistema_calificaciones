import tkinter as tk
from tkinter import font, messagebox, simpledialog, ttk

import api
import centro
import estudiantes
import ui
import usuarios

root = tk.Tk()
root.title("Sistema de Calificaciones")
root.geometry("900x600")
ttk.Style().configure("Treeview", rowheight=font.nametofont("TkDefaultFont").metrics("linespace") + 8)


def cambiar_clave():
    clave = simpledialog.askstring("Cambiar clave", "Nueva clave:", show="*", parent=root)
    if clave and ui.intentar(api.llamar, "PUT", "/clave", {"clave": clave}) is not None:
        messagebox.showinfo("Listo", "Clave cambiada")


def principal(yo):
    barra = ttk.Frame(root, padding=5)
    barra.pack(fill="x")
    ttk.Label(barra, text=f"{yo['nombre']} ({yo['rol']})").pack(side="left")
    ttk.Button(barra, text="Cerrar sesión", command=cerrar_sesion).pack(side="right")
    ttk.Button(barra, text="Cambiar clave", command=cambiar_clave).pack(side="right")
    pestanas = ttk.Notebook(root)
    pestanas.pack(fill="both", expand=True)
    pestanas.add(estudiantes.crear(pestanas, yo), text="Secciones y estudiantes")
    if yo["rol"] == "admin":
        ttk.Button(barra, text="Datos del centro", command=lambda: centro.abrir(root)).pack(side="right")
        pestanas.add(usuarios.crear(pestanas), text="Usuarios")


def cerrar_sesion():
    ui.intentar(api.llamar, "DELETE", "/sesion")
    api.token = None
    for widget in root.winfo_children():
        widget.destroy()
    mostrar_login()


def mostrar_login():
    login = ttk.Frame(root, padding=20)
    login.place(relx=0.5, rely=0.4, anchor="center")
    campos = ui.form(login, [("usuario", "Usuario", None), ("clave", "Clave", "*")])

    def entrar(event=None):
        r = ui.intentar(api.llamar, "POST", "/login", ui.valores(campos))
        if not r:
            return
        api.token = r["token"]
        root.unbind("<Return>")
        login.destroy()
        yo = r["usuario"]
        if not r["configurado"]:
            messagebox.showinfo("Primer inicio", "Complete los datos del centro y luego sus datos como directora, con una clave nueva.")
            centro.abrir(root)
            mis_datos = next(u for u in api.llamar("GET", "/usuarios") if u["id"] == yo["id"])
            yo.update(usuarios.editar(root, mis_datos))
        principal(yo)

    ttk.Button(login, text="Entrar", command=entrar).grid(row=2, column=1, sticky="w", padx=5, pady=10)
    root.bind("<Return>", entrar)


mostrar_login()
root.mainloop()
