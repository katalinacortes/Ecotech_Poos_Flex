from persistencia.conexion import abrir_conexion, obtener_motor


def _asegurar_columna_rol_sqlite(cursor) -> None:
    cursor.execute("PRAGMA table_info(usuario);")
    columnas = [fila[1] for fila in cursor.fetchall()]
    if columnas and "rol" not in columnas:
        cursor.execute(
            "ALTER TABLE usuario ADD COLUMN rol TEXT NOT NULL DEFAULT 'empleado';"
        )


def _asegurar_columnas_proyecto_y_registro_sqlite(cursor) -> None:
    cursor.execute("PRAGMA table_info(proyecto);")
    cols_proyecto = [fila[1] for fila in cursor.fetchall()]
    if cols_proyecto:
        if "estado_proyecto" not in cols_proyecto:
            cursor.execute(
                "ALTER TABLE proyecto ADD COLUMN estado_proyecto TEXT NOT NULL DEFAULT 'activo';"
            )
        if "fecha_cierre" not in cols_proyecto:
            cursor.execute(
                "ALTER TABLE proyecto ADD COLUMN fecha_cierre TEXT;"
            )

    cursor.execute("PRAGMA table_info(registro_tiempo);")
    cols_registro = [fila[1] for fila in cursor.fetchall()]
    if cols_registro:
        if "estado_revision" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN estado_revision TEXT NOT NULL DEFAULT 'pendiente';"
            )
        if "motivo_rechazo" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN motivo_rechazo TEXT;"
            )
        if "revisado_por_id" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN revisado_por_id INTEGER;"
            )
        if "fecha_revision" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN fecha_revision TEXT;"
            )


def _asegurar_columnas_proyecto_y_registro_mysql(cursor) -> None:
    cursor.execute("SHOW COLUMNS FROM proyecto;")
    cols_proyecto = [fila[0] for fila in cursor.fetchall()]
    if cols_proyecto:
        if "estado_proyecto" not in cols_proyecto:
            cursor.execute(
                "ALTER TABLE proyecto ADD COLUMN estado_proyecto VARCHAR(20) NOT NULL DEFAULT 'activo';"
            )
        if "fecha_cierre" not in cols_proyecto:
            cursor.execute(
                "ALTER TABLE proyecto ADD COLUMN fecha_cierre DATE NULL;"
            )

    cursor.execute("SHOW COLUMNS FROM registro_tiempo;")
    cols_registro = [fila[0] for fila in cursor.fetchall()]
    if cols_registro:
        if "estado_revision" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN estado_revision VARCHAR(20) NOT NULL DEFAULT 'pendiente';"
            )
        if "motivo_rechazo" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN motivo_rechazo TEXT NULL;"
            )
        if "revisado_por_id" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN revisado_por_id INT NULL;"
            )
        if "fecha_revision" not in cols_registro:
            cursor.execute(
                "ALTER TABLE registro_tiempo ADD COLUMN fecha_revision DATETIME NULL;"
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
                estado_proyecto TEXT NOT NULL DEFAULT 'activo',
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
                estado_revision TEXT NOT NULL DEFAULT 'pendiente',
                motivo_rechazo TEXT,
                revisado_por_id INTEGER,
                fecha_revision TEXT,
                FOREIGN KEY (empleado_id) REFERENCES empleado(id),
                FOREIGN KEY (proyecto_id) REFERENCES proyecto(id),
                FOREIGN KEY (revisado_por_id) REFERENCES empleado(id)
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
            """
            CREATE TABLE IF NOT EXISTS asignacion_proyecto (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                proyecto_id INTEGER NOT NULL,
                empleado_id INTEGER NOT NULL,
                UNIQUE(proyecto_id, empleado_id),
                FOREIGN KEY (proyecto_id) REFERENCES proyecto(id),
                FOREIGN KEY (empleado_id) REFERENCES empleado(id)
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
                estado_proyecto VARCHAR(20) NOT NULL DEFAULT 'activo',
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
                estado_revision VARCHAR(20) NOT NULL DEFAULT 'pendiente',
                motivo_rechazo TEXT NULL,
                revisado_por_id INT NULL,
                fecha_revision DATETIME NULL,
                CONSTRAINT fk_registro_empleado
                    FOREIGN KEY (empleado_id) REFERENCES empleado(id),
                CONSTRAINT fk_registro_proyecto
                    FOREIGN KEY (proyecto_id) REFERENCES proyecto(id),
                CONSTRAINT fk_registro_revisor
                    FOREIGN KEY (revisado_por_id) REFERENCES empleado(id)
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
            CREATE TABLE IF NOT EXISTS asignacion_proyecto (
                id INT PRIMARY KEY AUTO_INCREMENT,
                proyecto_id INT NOT NULL,
                empleado_id INT NOT NULL,
                CONSTRAINT uq_asignacion_proyecto_empleado UNIQUE (proyecto_id, empleado_id),
                CONSTRAINT fk_asignacion_proyecto FOREIGN KEY (proyecto_id) REFERENCES proyecto(id),
                CONSTRAINT fk_asignacion_empleado FOREIGN KEY (empleado_id) REFERENCES empleado(id)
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
        _asegurar_columnas_proyecto_y_registro_sqlite(cursor)
    elif motor == "mysql":
        _asegurar_columnas_proyecto_y_registro_mysql(cursor)

    _insertar_empleado_inicial(cursor, motor)

    conexion.commit()
    cursor.close()
    conexion.close()


if __name__ == "__main__":
    crear_tablas()
    print("Base de datos preparada correctamente.")