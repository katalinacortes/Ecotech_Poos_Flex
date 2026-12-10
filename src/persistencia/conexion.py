# Módulo de conexión: es el ÚNICO lugar del programa que sabe cómo conectarse a la base de datos.
# Todos los DAO (empleado_dao, proyecto_dao, etc.) llaman a abrir_conexion() en vez de conectarse por su cuenta.

import os  # Permite leer variables de entorno (os.getenv)
from dotenv import load_dotenv  # Lee el archivo .env y carga sus valores como variables de entorno
import pymysql  # Librería para conectarse a una base de datos MySQL
import sqlite3  # Librería incluida en Python para usar SQLite (base de datos en un archivo, ej: ecotech.db)

# Carga el archivo .env (DB_ENGINE, DB_NAME, DB_HOST, etc.) al importar este módulo.
# Así las claves y la configuración no quedan escritas dentro del código.
load_dotenv()


def obtener_motor() -> str:
    # Lee DB_ENGINE del .env; si no existe, usa "sqlite" por defecto.
    # .strip() quita espacios y .lower() lo pasa a minúsculas ("MySQL " -> "mysql").
    return os.getenv("DB_ENGINE", "sqlite").strip().lower()


def marcador_parametro() -> str:
    """Devuelve el marcador de parámetros SQL según el motor ("?" en SQLite, "%s" en MySQL)."""
    # Cada motor usa un símbolo distinto para los valores en una consulta:
    #   SQLite: SELECT * FROM empleado WHERE id = ?
    #   MySQL:  SELECT * FROM empleado WHERE id = %s
    # Usar marcadores (en vez de pegar el valor en el texto) evita la inyección SQL.
    return "?" if obtener_motor() == "sqlite" else "%s"


def abrir_conexion():
    # Averigua qué motor se configuró en el .env ("sqlite" o "mysql").
    motor = obtener_motor()

    # ---------- Caso 1: SQLite ----------
    if motor == "sqlite":
        # Nombre (o ruta) del archivo de la base de datos; por defecto "ecotech.db".
        ruta_bd = os.getenv("DB_NAME", "ecotech.db")
        # Si es una ruta relativa, se toma desde la carpeta principal del proyecto
        # (la que contiene "src"), así da igual desde qué carpeta se ejecute el programa.
        if not os.path.isabs(ruta_bd):
            carpeta_proyecto = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            ruta_bd = os.path.join(carpeta_proyecto, ruta_bd)
        # Abre el archivo (si no existe, SQLite lo crea) y devuelve la conexión.
        return sqlite3.connect(ruta_bd)

    # ---------- Caso 2: MySQL ----------
    if motor == "mysql":
        # El puerto viene del .env como texto; por defecto "3306" (puerto estándar de MySQL).
        puerto_texto = os.getenv("DB_PORT", "3306")
        try:
            # Se convierte a número entero porque pymysql necesita un int.
            puerto = int(puerto_texto)
        except ValueError as error:
            # Si el .env tiene algo como DB_PORT=abc, se muestra un mensaje claro.
            # "from error" conserva el error original para poder depurarlo.
            raise ValueError(f"El puerto de MySQL '{puerto_texto}' no es válido.") from error

        # Abre la conexión con el servidor MySQL usando los datos del .env.
        return pymysql.connect(
            host=os.getenv("DB_HOST", "localhost"),  # Dirección del servidor (localhost = este mismo PC)
            port=puerto,  # Puerto del servidor (normalmente 3306)
            user=os.getenv("DB_USER", ""),  # Usuario de MySQL
            password=os.getenv("DB_PASSWORD", ""),  # Contraseña de ese usuario
            database=os.getenv("DB_NAME", "ecotech"),  # Nombre de la base de datos a usar
            charset="utf8mb4",  # Codificación que soporta tildes, ñ y emojis
        )

    # ---------- Caso 3: motor desconocido ----------
    # Si DB_ENGINE no es "sqlite" ni "mysql" (ej: un error de tipeo), se detiene con un mensaje claro.
    raise ValueError(f"Motor de base de datos no soportado: {motor}")
