from html import escape

import logica

CURSOS = ["1ro", "2do", "3ro", "4to", "5to", "6to"]
PERIODOS = {"1": "agosto - octubre", "2": "noviembre - enero", "3": "febrero - marzo", "4": "abril - junio"}
ESTILO = """<style>
body { font-family: Arial, sans-serif; font-size: 12px; color: #222; margin: 20px; }
.pagina { page-break-after: always; max-width: 900px; margin: 0 auto 40px; }
h1 { font-size: 17px; margin: 0; text-align: center; }
h2 { font-size: 14px; margin: 14px 0; text-align: center; }
.centro { text-align: center; font-size: 11px; color: #555; }
.datos span { display: inline-block; margin: 0 30px 8px 0; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #555; padding: 5px; text-align: center; }
th { background: #e9eef6; }
td:first-child, th:first-child { text-align: left; }
.leyenda { font-size: 10px; color: #444; margin-top: 10px; line-height: 1.5; }
.firmas { display: flex; justify-content: space-around; margin-top: 70px; }
.firmas div { border-top: 1px solid #000; width: 35%; text-align: center; padding-top: 4px; }
.boton { position: fixed; top: 15px; right: 15px; padding: 10px 20px; font-size: 14px; cursor: pointer; }
@media print { .boton { display: none; } .pagina { margin: 0; } body { margin: 0; } }
</style>"""


def valor(x):
    if x is None:
        return ""
    return f"{x:.2f}" if isinstance(x, float) else str(x)


def generar(centro, seccion, directora, periodo, competencias, estudiantes):
    """estudiantes: lista de (estudiante, áreas). periodo: "1" a "4" para el parcial o "final"."""
    codigos = [c["codigo"] for c in competencias]
    if periodo == "final":
        titulo = "Informe final de calificaciones"
        columnas = ["Asignatura"] + codigos + ["Final", "Nivel", "Rec. final", "Rec. especial", "Situación"]

        def fila(a):
            return [a["asignatura"]] + [a[c] for c in codigos] + [
                a["final"], a["rango"], a["rec_final"], a["rec_especial"], a["situacion"]]
    else:
        titulo = f"Informe parcial de calificaciones - Periodo {periodo} ({PERIODOS[periodo]})"
        columnas = ["Asignatura"] + [t for c in codigos for t in (c, f"RP{periodo}")]

        def fila(a):
            return [a["asignatura"]] + [a[f"{c}_{t}{periodo}"] for c in codigos for t in ("P", "RP")]

    encabezado = "".join(f"<th>{escape(c)}</th>" for c in columnas)
    datos_centro = " · ".join(f"{nombre}: {escape(centro[clave])}" for clave, nombre in (
        ("codigo", "Código"), ("distrito", "Distrito"), ("regional", "Regional"), ("telefono", "Teléfono")) if centro.get(clave))
    leyenda = " · ".join(f"<b>{c['codigo']}</b>: {escape(c['titulo'])}" for c in competencias)
    paginas = []
    for e, areas in estudiantes:
        filas = "".join("<tr>" + "".join(f"<td>{escape(valor(x))}</td>" for x in fila(a)) + "</tr>" for a in areas)
        estado = f"<p><b>Estado general:</b> {logica.estado(areas)}</p>" if periodo == "final" else ""
        paginas.append(f"""<div class="pagina">
<h1>{escape(centro.get("nombre", ""))}</h1>
<div class="centro">{datos_centro}<br>{escape(centro.get("direccion") or "")}</div>
<h2>{titulo}</h2>
<div class="datos">
<span><b>Estudiante:</b> {e["numero"]}. {escape(e["nombre"])}</span>
<span><b>Curso:</b> {CURSOS[seccion["curso"] - 1]} {escape(seccion["letra"])}</span>
<span><b>Año escolar:</b> {escape(seccion["anio_escolar"])}</span>
</div>
<table><tr>{encabezado}</tr>{filas}</table>
{estado}
<div class="leyenda">{leyenda}<br>
<b>Niveles:</b> menos de 65 Insuficiente · 65 a 76 En proceso · 77 a 88 Logrado · 89 a 100 Destacado</div>
<div class="firmas"><div>{escape(seccion["tutor_nombre"])}<br>Maestro/a</div><div>{escape(directora)}<br>Director/a</div></div>
</div>""")
    cuerpo = "".join(paginas) or "<p>No hay estudiantes para este informe.</p>"
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{titulo}</title>{ESTILO}</head>
<body><button class="boton" onclick="window.print()">Imprimir</button>{cuerpo}</body></html>"""
