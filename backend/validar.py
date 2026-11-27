import re
from datetime import datetime

FORMATOS = {
    "cedula": (r"\d{3}-\d{7}-\d", "Cédula inválida, use el formato 000-0000000-0"),
    "correo": (r"[^@\s]+@[^@\s]+\.[^@\s]+", "Correo electrónico inválido"),
    "telefono": (r"\d{10}", "Teléfono inválido, debe tener 10 dígitos"),
    "anio_escolar": (r"\d{4}-\d{4}", "Año escolar inválido, use el formato 2026-2027"),
    "clave": (r".{4,}", "La clave debe tener al menos 4 caracteres"),
}


def fecha(texto):
    return datetime.strptime(texto, "%d/%m/%Y").date()


def validar(datos, obligatorios):
    for campo in obligatorios:
        if not str(datos.get(campo) or "").strip():
            raise ValueError(f"Falta el campo obligatorio: {campo.replace('_', ' ')}")
    for campo, valor in datos.items():
        if not valor:
            continue
        if campo in FORMATOS and not re.fullmatch(FORMATOS[campo][0], str(valor)):
            raise ValueError(FORMATOS[campo][1])
        if campo.startswith("fecha"):
            try:
                fecha(valor)
            except ValueError:
                raise ValueError(f"Fecha inválida en {campo.replace('_', ' ')}, use dd/mm/aaaa") from None
