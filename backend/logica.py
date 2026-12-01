APROBADO = 65


def rango(nota):
    if nota is None:
        return ""
    return "Insuficiente" if nota < 65 else "En proceso" if nota < 77 else "Logrado" if nota < 89 else "Destacado"


def promedio(valores):
    v = [x for x in valores if x is not None]
    return round(sum(v) / len(v), 2) if v else None


def estado(areas):
    """Estado general del estudiante según la situación de todas sus áreas."""
    situaciones = [a["situacion"] for a in areas]
    if not situaciones or "" in situaciones:
        return "En curso"
    if all(s == "Aprobada" for s in situaciones):
        return "Promovido/a"
    if "Reprobada" in situaciones:
        return "Aplazado/a"
    return "Pendiente de recuperación"


def area(competencias, notas, finales):
    """Calificaciones de un estudiante en un área.
    notas: {(competencia_id, periodo): fila de notas}. finales: fila de notas_finales o {}."""
    fila, promedios, por_periodo = {}, [], {p: [] for p in range(1, 5)}
    for c in competencias:
        validas = []
        for p in range(1, 5):
            n = notas.get((c["id"], p), {})
            fila[f"{c['codigo']}_P{p}"], fila[f"{c['codigo']}_RP{p}"] = n.get("nota"), n.get("rp")
            validas.append(n.get("rp") if n.get("rp") is not None else n.get("nota"))
            por_periodo[p].append(validas[-1])
        fila[c["codigo"]] = promedio(validas)
        promedios.append(fila[c["codigo"]])
    for p, valores in por_periodo.items():
        fila[f"P{p}"] = promedio(valores)  # promedio del área en el periodo
    final = promedio(promedios)
    rf, re = finales.get("rec_final"), finales.get("rec_especial")
    if final is None:
        situacion = ""
    elif any(x is not None and x >= APROBADO for x in (final, rf, re)):
        situacion = "Aprobada"
    else:
        situacion = "Va a rec. final" if rf is None else "Va a rec. especial" if re is None else "Reprobada"
    return fila | {"final": final, "rango": rango(final), "rec_final": rf, "rec_especial": re, "situacion": situacion}
