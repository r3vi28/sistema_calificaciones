import json
import tkinter as tk
from urllib.request import urlopen

API = "http://127.0.0.1:8000"


def servidor_activo():
    try:
        with urlopen(API + "/estado", timeout=3) as r:
            return json.load(r)["ok"]
    except OSError:
        return False


root = tk.Tk()
root.title("Sistema de Calificaciones")
root.geometry("900x600")
texto = "Conectado al servidor" if servidor_activo() else "Sin conexión con el servidor"
tk.Label(root, text=texto).pack(pady=20)
root.mainloop()
