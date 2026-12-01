import hashlib
import sqlite3
from pathlib import Path

RUTA = Path(__file__).with_name("calificaciones.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS centro (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    nombre TEXT NOT NULL,
    codigo TEXT NOT NULL,
    direccion TEXT,
    telefono TEXT,
    distrito TEXT,
    regional TEXT,
    anio_escolar TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY,
    usuario TEXT NOT NULL UNIQUE,
    clave TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('admin', 'maestro')),
    nombre TEXT NOT NULL,
    telefono TEXT,
    direccion TEXT,
    correo TEXT,
    sexo TEXT,
    nacionalidad TEXT,
    fecha_nac TEXT,
    estado_civil TEXT,
    cedula TEXT,
    otra_actividad INTEGER NOT NULL DEFAULT 0,
    otra_actividad_desc TEXT,
    titulo TEXT,
    especializacion TEXT
);

CREATE TABLE IF NOT EXISTS secciones (
    id INTEGER PRIMARY KEY,
    curso INTEGER NOT NULL CHECK (curso BETWEEN 1 AND 6),
    letra TEXT NOT NULL,
    anio_escolar TEXT NOT NULL,
    tutor_id INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    tutor_nombre TEXT NOT NULL,
    director_nombre TEXT,
    UNIQUE (curso, letra, anio_escolar)
);

CREATE TABLE IF NOT EXISTS estudiantes (
    id INTEGER PRIMARY KEY,
    seccion_id INTEGER NOT NULL REFERENCES secciones(id) ON DELETE CASCADE,
    numero INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    nacionalidad TEXT,
    sexo TEXT,
    fecha_nac TEXT,
    registrado INTEGER NOT NULL DEFAULT 0,
    libro TEXT,
    folio TEXT,
    parentesco TEXT,
    direccion TEXT,
    fecha_inscripcion TEXT,
    retirado INTEGER NOT NULL DEFAULT 0,
    fecha_retiro TEXT,
    condicion_final TEXT,
    padre TEXT,
    madre TEXT,
    tutor TEXT,
    UNIQUE (seccion_id, numero)
);

CREATE TABLE IF NOT EXISTS asignaturas (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    solo_segundo_ciclo INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS seccion_asignaturas (
    seccion_id INTEGER NOT NULL REFERENCES secciones(id) ON DELETE CASCADE,
    asignatura_id INTEGER NOT NULL REFERENCES asignaturas(id),
    maestro_id INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    maestro_nombre TEXT NOT NULL,
    PRIMARY KEY (seccion_id, asignatura_id)
);

CREATE TABLE IF NOT EXISTS competencias (
    id INTEGER PRIMARY KEY,
    curso INTEGER NOT NULL CHECK (curso BETWEEN 1 AND 6),
    codigo TEXT NOT NULL,
    titulo TEXT NOT NULL,
    descripcion TEXT,
    activa INTEGER NOT NULL DEFAULT 1
);

CREATE UNIQUE INDEX IF NOT EXISTS competencia_activa ON competencias (curso, codigo) WHERE activa = 1;

CREATE TABLE IF NOT EXISTS notas (
    estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id) ON DELETE CASCADE,
    asignatura_id INTEGER NOT NULL REFERENCES asignaturas(id),
    competencia_id INTEGER NOT NULL REFERENCES competencias(id),
    periodo INTEGER NOT NULL CHECK (periodo BETWEEN 1 AND 4),
    nota INTEGER CHECK (nota BETWEEN 0 AND 100),
    rp INTEGER CHECK (rp BETWEEN 0 AND 100),
    PRIMARY KEY (estudiante_id, asignatura_id, competencia_id, periodo)
);

CREATE TABLE IF NOT EXISTS notas_finales (
    estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id) ON DELETE CASCADE,
    asignatura_id INTEGER NOT NULL REFERENCES asignaturas(id),
    rec_final INTEGER CHECK (rec_final BETWEEN 0 AND 100),
    rec_especial INTEGER CHECK (rec_especial BETWEEN 0 AND 100),
    PRIMARY KEY (estudiante_id, asignatura_id)
);
"""

ASIGNATURAS = [
    ("Lengua Española", 0),
    ("Matemática", 0),
    ("Ciencias Sociales", 0),
    ("Ciencias de la Naturaleza", 0),
    ("Lenguas Extranjeras (Inglés)", 1),
    ("Educación Física", 0),
    ("Formación Integral Humana y Religiosa", 0),
    ("Educación Artística", 0),
]

COMPETENCIAS = [
    ("C1", "Comunicativa"),
    ("C2", "Pensamiento lógico, creativo y crítico; Resolución de problemas; Científica y tecnológica"),
    ("C3", "Ética y ciudadana; Desarrollo personal y espiritual; Ambiental y de la salud"),
]


def conectar():
    con = sqlite3.connect(RUTA)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def q(sql, params=()):
    with conectar() as con:
        return [dict(fila) for fila in con.execute(sql, params)]


def x(sql, params=()):
    with conectar() as con:
        return con.execute(sql, params).lastrowid


def hash_clave(clave):
    return hashlib.sha256(clave.encode()).hexdigest()


def init():
    with conectar() as con:
        con.executescript(ESQUEMA)
        try:  # bases de datos creadas antes de guardar la directora por sección
            con.execute("ALTER TABLE secciones ADD COLUMN director_nombre TEXT")
        except sqlite3.OperationalError:
            pass
        con.execute("UPDATE secciones SET director_nombre = (SELECT nombre FROM usuarios WHERE rol = 'admin' ORDER BY id LIMIT 1) WHERE director_nombre IS NULL")
        con.executemany("INSERT OR IGNORE INTO asignaturas (nombre, solo_segundo_ciclo) VALUES (?, ?)", ASIGNATURAS)
        con.executemany(
            "INSERT OR IGNORE INTO competencias (curso, codigo, titulo) VALUES (?, ?, ?)",
            [(curso, codigo, titulo) for curso in range(1, 7) for codigo, titulo in COMPETENCIAS],
        )
        con.execute(
            "INSERT OR IGNORE INTO usuarios (usuario, clave, rol, nombre) VALUES ('admin', ?, 'admin', 'Administrador')",
            (hash_clave("admin"),),
        )
