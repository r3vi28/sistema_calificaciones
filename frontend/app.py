from tkinter import font, messagebox, simpledialog

import ttkbootstrap as ttk

import api
import boletin
import calificaciones
import centro
import competencias
import estudiantes
import ui
import usuarios

root = ttk.Window(title="Sistema de Calificaciones", themename="cosmo")
ui.maximizar(root)
ttk.Style().configure("Treeview", rowheight=font.nametofont("TkDefaultFont").metrics("linespace") + 12)
ROLES = {"admin": "Directora", "maestro": "Maestro/a"}


def cambiar_clave():
    clave = simpledialog.askstring("Cambiar clave", "Nueva clave:", show="*", parent=root)
    if clave and ui.intentar(api.llamar, "PUT", "/clave", {"clave": clave}) is not None:
        messagebox.showinfo("Listo", "Clave cambiada")


def limpiar():
    for widget in root.winfo_children():
        widget.destroy()


def principal(yo):
    limpiar()  # evita que la pantalla principal se dibuje dos veces
    barra = ttk.Frame(root, padding=(15, 10), bootstyle="primary")
    barra.pack(fill="x")
    ttk.Label(barra, text="Sistema de Calificaciones", font=("", 14, "bold"), bootstyle="inverse-primary").pack(side="left")
    ttk.Label(barra, text=f"     {yo['nombre']} · {ROLES[yo['rol']]}", bootstyle="inverse-primary").pack(side="left")
    ttk.Button(barra, text="Cerrar sesión", command=cerrar_sesion, bootstyle="light").pack(side="right", padx=3)
    ttk.Button(barra, text="Cambiar clave", command=cambiar_clave, bootstyle="light").pack(side="right", padx=3)
    pestanas = ttk.Notebook(root, padding=10)
    pestanas.pack(fill="both", expand=True)
    pestanas.add(estudiantes.crear(pestanas, yo), text="Secciones y estudiantes")
    pestanas.add(calificaciones.crear(pestanas, yo), text="Registrar calificaciones")
    pestanas.add(boletin.crear(pestanas, yo), text="Resumen e informes")
    if yo["rol"] == "admin":
        ttk.Button(barra, text="Datos del centro", command=lambda: (centro.abrir(root), principal(yo)), bootstyle="light").pack(side="right", padx=3)
        pestanas.add(usuarios.crear(pestanas), text="Usuarios")
        pestanas.add(competencias.crear(pestanas), text="Competencias")


def cerrar_sesion():
    ui.intentar(api.llamar, "DELETE", "/sesion")
    api.token = None
    limpiar()
    mostrar_login()


def mostrar_login():
    login = ttk.Frame(root, padding=30)
    login.place(relx=0.5, rely=0.4, anchor="center")
    ttk.Label(login, text="Sistema de Calificaciones", font=("", 20, "bold"), bootstyle="primary").pack()
    ttk.Label(login, text="Inicie sesión para continuar", bootstyle="secondary").pack(pady=(0, 20))
    formulario = ttk.Frame(login)
    formulario.pack()
    campos = ui.form(formulario, [("usuario", "Usuario", None), ("clave", "Clave", "*")])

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

    ttk.Button(login, text="Entrar", command=entrar, bootstyle="primary").pack(fill="x", pady=(15, 0))
    root.bind("<Return>", entrar)


mostrar_login()
root.mainloop()
