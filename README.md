# Sistema de Calificaciones

Registro de calificaciones de nivel primario (1ro a 6to). Dos proyectos en un mismo repositorio:

- `backend/`: servidor HTTP (Python + SQLite). Guarda los datos y aplica las reglas.
- `frontend/`: cliente de escritorio (Python + Tkinter). Se comunica con el servidor.

El backend solo usa la librería estándar de Python 3. El frontend usa `ttkbootstrap` (temas modernos para Tkinter).

## Instalar (una sola vez)
```
python3 -m venv .venv
.venv/bin/pip install -r frontend/requirements.txt
```

## Ejecutar
En una terminal, el servidor:
```
cd backend
python3 server.py
```
En otra terminal, el cliente:
```
.venv/bin/python frontend/app.py
```
