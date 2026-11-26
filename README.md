# Sistema de Calificaciones

Registro de calificaciones de nivel primario (1ro a 6to). Dos proyectos en un mismo repositorio:

- `backend/`: servidor HTTP (Python + SQLite). Guarda los datos y aplica las reglas.
- `frontend/`: cliente de escritorio (Python + Tkinter). Se comunica con el servidor.

Solo usa la librería estándar de Python 3 (no hay que instalar nada).

## Ejecutar
En una terminal, el servidor:
```
cd backend
python3 server.py
```
En otra terminal, el cliente:
```
cd frontend
python3 app.py
```
