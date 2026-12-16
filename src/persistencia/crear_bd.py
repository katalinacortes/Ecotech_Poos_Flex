from persistencia.conexion import abrir_conexion, obtener_motor


def _asegurar_columna_rol_sqlite(cursor) -> None:
    cursor.execute("PRAGMA table_info(usuario);")
    columnas = [fila[1] for fila in cursor.fetchall()]
    if columnas and "rol" not in columnas:
        cursor.execute(
            "ALTER TABLE usuario ADD COLUMN rol TEXT NOT NULL DEFAULT 'empleado';"
        )


# Columnas agregadas después de la primera versión de la base de datos.
# Si la BD ya existía, CREATE TABLE IF NOT EXISTS no las crea, así que se agregan aquí.
# Formato: (tabla, columna, definición SQLite, definición MySQL)
_COLUMNAS_NUEVAS = [
    ("proyecto", "estado", "TEXT NOT NULL DEFAULT 'activo'", "VARCHAR(10) NOT NULL DEFAULT 'activo'"),
    ("proyecto", "fecha_cierre", "TEXT", "DATE NULL"),
    ("registro_tiempo", "estado", "TEXT NOT NULL DEFAULT 'pendiente'", "VARCHAR(10) NOT NULL DEFAULT 'pendiente'"),
    ("registro_tiempo", "motivo_rechazo", "TEXT", "VARCHAR(200) NULL"),
    ("registro_tiempo", "revisado_por", "TEXT", "VARCHAR(150) NULL"),
    ("registro_tiempo", "fecha_revision", "TEXT", "DATE NULL"),
    ("registro_tiempo", "ultima_decision", "TEXT", "VARCHAR(10) NULL"),
]


def _columnas_de(cursor, motor: str, tabla: str) -> set[str]:
    if motor == "sqlite":
        cursor.execute(f"PRAGMA table_info({tabla});")
        return {fila[1] for fila in cursor.fetchall()}
    cursor.execute(
        "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s",
        (tabla,),
    )
    return {fila[0] for fila in cursor.fetchall()}


def _asegurar_columnas_nuevas(cursor, motor: str) -> None:
    for tabla, columna, def_sqlite, def_mysql in _COLUMNAS_NUEVAS:
        if columna not in _columnas_de(cursor, motor, tabla):
            definicion = def_sqlite if motor == "sqlite" else def_mysql
            cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion};")
    # Registros revisados antes de existir ultima_decision: su decisión es su estado actual.
    cursor.execute(
        "UPDATE registro_tiempo SET ultima_decision = estado "
        "WHERE ultima_decision IS NULL AND estado IN ('aprobado', 'rechazado');"
    )


def _insertar_empleado_inicial(cursor, motor: str) -> None:
    if motor == "sqlite":
        cursor.execute(
            """
            INSERT OR IGNORE INTO empleado (id, nombre, correo, salario, fecha_inicio_contrato, departamento_id)
            VALUES (1, 'Empleado Base', 'base@ecotech.local', 500000.0, NULL, NULL);
            """
        )
    elif motor == "mysql":
        cursor.execute(
            """
            INSERT IGNORE INTO empleado (id, nombre, correo, salario, fecha_inicio_contrato, departamento_id)
            VALUES (1, 'Empleado Base', 'base@ecotech.local', 500000.00, NULL, NULL);
            """
        )


def crear_tablas() -> None:
    conexion = abrir_conexion()
    cursor = conexion.cursor()
    motor = obtener_motor()

    if motor == "sqlite":
        cursor.execute("PRAGMA foreign_keys = ON;")
        sentencias = [
            """
            CREATE TABLE IF NOT EXISTS departamento (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS empleado (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                correo TEXT NOT NULL UNIQUE,
                salario REAL NOT NULL DEFAULT 0.0,
                fecha_inicio_contrato TEXT,
                departamento_id INTEGER,
                FOREIGN KEY (departamento_id) REFERENCES departamento(id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS proyecto (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre_proyecto TEXT NOT NULL,
                descripcion TEXT,
                fecha_de_inicio TEXT,
                estado TEXT NOT NULL DEFAULT 'activo'
                    CHECK (estado IN ('activo', 'cerrado')),
                fecha_cierre TEXT
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS registro_tiempo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                horas_trabajadas REAL NOT NULL,
                descripcion_de_tareas TEXT NOT NULL,
                empleado_id INTEGER,
                proyecto_id INTEGER,
                estado TEXT NOT NULL DEFAULT 'pendiente'
                    CHECK (estado IN ('pendiente', 'aprobado', 'rechazado')),
                motivo_rechazo TEXT,
                revisado_por TEXT,
                fecha_revision TEXT,
                ultima_decision TEXT,
                FOREIGN KEY (empleado_id) REFERENCES empleado(id),
                FOREIGN KEY (proyecto_id) REFERENCES proyecto(id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS usuario (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre_usuario TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                rol TEXT NOT NULL DEFAULT 'empleado',
                empleado_id INTEGER NOT NULL UNIQUE,
                FOREIGN KEY (empleado_id) REFERENCES empleado(id)
            );
            """,
            # Tabla intermedia: un empleado puede estar en varios proyectos
            # y un proyecto puede tener varios empleados (relación muchos a muchos).
            """
            CREATE TABLE IF NOT EXISTS empleado_proyecto (
                empleado_id INTEGER NOT NULL,
                proyecto_id INTEGER NOT NULL,
                PRIMARY KEY (empleado_id, proyecto_id),
                FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
                FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
            );
            """,
        ]
    elif motor == "mysql":
        sentencias = [
            """
            CREATE TABLE IF NOT EXISTS departamento (
                id INT PRIMARY KEY AUTO_INCREMENT,
                nombre VARCHAR(80) NOT NULL UNIQUE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS empleado (
                id INT PRIMARY KEY AUTO_INCREMENT,
                nombre VARCHAR(80) NOT NULL,
                correo VARCHAR(150) NOT NULL UNIQUE,
                salario DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
                fecha_inicio_contrato DATE NULL,
                departamento_id INT NULL,
                CONSTRAINT fk_empleado_departamento
                    FOREIGN KEY (departamento_id) REFERENCES departamento(id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS proyecto (
                id INT PRIMARY KEY AUTO_INCREMENT,
                nombre_proyecto VARCHAR(100) NOT NULL,
                descripcion TEXT NULL,
                fecha_de_inicio DATE NULL,
                estado VARCHAR(10) NOT NULL DEFAULT 'activo',
                fecha_cierre DATE NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS registro_tiempo (
                id INT PRIMARY KEY AUTO_INCREMENT,
                fecha DATE NOT NULL,
                horas_trabajadas DECIMAL(5, 2) NOT NULL,
                descripcion_de_tareas VARCHAR(200) NOT NULL,
                empleado_id INT NULL,
                proyecto_id INT NULL,
                estado VARCHAR(10) NOT NULL DEFAULT 'pendiente',
                motivo_rechazo VARCHAR(200) NULL,
                revisado_por VARCHAR(150) NULL,
                fecha_revision DATE NULL,
                ultima_decision VARCHAR(10) NULL,
                CONSTRAINT fk_registro_empleado
                    FOREIGN KEY (empleado_id) REFERENCES empleado(id),
                CONSTRAINT fk_registro_proyecto
                    FOREIGN KEY (proyecto_id) REFERENCES proyecto(id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS usuario (
                id INT PRIMARY KEY AUTO_INCREMENT,
                nombre_usuario VARCHAR(40) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                rol VARCHAR(20) NOT NULL DEFAULT 'empleado',
                empleado_id INT NOT NULL UNIQUE,
                CONSTRAINT fk_usuario_empleado
                    FOREIGN KEY (empleado_id) REFERENCES empleado(id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS empleado_proyecto (
                empleado_id INT NOT NULL,
                proyecto_id INT NOT NULL,
                PRIMARY KEY (empleado_id, proyecto_id),
                CONSTRAINT fk_asignacion_empleado
                    FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
                CONSTRAINT fk_asignacion_proyecto
                    FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
            );
            """,
        ]
    else:
        conexion.close()
        raise ValueError(f"Motor de base de datos no soportado: {motor}")

    for sql in sentencias:
        cursor.execute(sql)

    if motor == "sqlite":
        _asegurar_columna_rol_sqlite(cursor)
    _asegurar_columnas_nuevas(cursor, motor)

    _insertar_empleado_inicial(cursor, motor)

    conexion.commit()
    cursor.close()
    conexion.close()


if __name__ == "__main__":
    crear_tablas()
    print("Base de datos preparada correctamente.")