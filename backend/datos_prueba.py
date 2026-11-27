"""Agrega 10 maestros de prueba: usuarios maestro1 a maestro10, clave 1234.
Uso (desde la carpeta backend): python3 datos_prueba.py"""
import random

import db

NOMBRES = [("Ana", "Femenino"), ("María", "Femenino"), ("Carmen", "Femenino"), ("Rosa", "Femenino"),
           ("Luisa", "Femenino"), ("Juan", "Masculino"), ("Pedro", "Masculino"), ("José", "Masculino"),
           ("Carlos", "Masculino"), ("Miguel", "Masculino")]
APELLIDOS = ["Pérez", "Rodríguez", "Martínez", "García", "Santos", "Reyes", "Díaz", "Castillo", "Núñez", "Peña"]

db.init()
for i in range(1, 11):
    nombre, sexo = random.choice(NOMBRES)
    db.x(
        "INSERT OR IGNORE INTO usuarios (usuario, clave, rol, nombre, cedula, telefono, correo, sexo, nacionalidad)"
        " VALUES (?, ?, 'maestro', ?, ?, ?, ?, ?, 'Dominicana')",
        (
            f"maestro{i}",
            db.hash_clave("1234"),
            f"{nombre} {random.choice(APELLIDOS)}",
            f"{random.randint(1, 999):03}-{random.randint(0, 9999999):07}-{random.randint(0, 9)}",
            f"809{random.randint(0, 9999999):07}",
            f"maestro{i}@correo.com",
            sexo,
        ),
    )
print("Maestros de prueba agregados (maestro1 a maestro10, clave 1234)")
