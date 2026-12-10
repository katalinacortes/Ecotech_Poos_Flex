# Script para crear las cuentas de ADMINISTRADOR.
# No está en el menú del programa: solo puede usarlo quien tenga acceso al código y al archivo .env.
#
# Uso:
#   1. En el archivo .env, escribe los 2 correos autorizados:
#        ADMIN_USUARIOS=admin1@ecotech.cl,admin2@ecotech.cl
#   2. Ejecuta:  py src/crear_admin.py

from persistencia.crear_bd import crear_tablas
from presentacion.entrada import leer_password
from servicios.autenticacion import MAX_ADMINISTRADORES, ServicioAutenticacion, correos_administradores


def main() -> None:
    crear_tablas()
    print("=== CREAR ADMINISTRADOR ===")

    try:
        autorizados = correos_administradores()
    except ValueError as err:
        print(f"Error en el .env: {err}")
        return

    if not autorizados:
        print("No hay administradores autorizados.")
        print(f"Agrega en el .env la línea ADMIN_USUARIOS con hasta {MAX_ADMINISTRADORES} correos, por ejemplo:")
        print("  ADMIN_USUARIOS=admin1@ecotech.cl,admin2@ecotech.cl")
        return

    print("Correos autorizados como administrador:")
    for correo in sorted(autorizados):
        print(f"  - {correo}")

    nombre = input("Nombre: ").strip()
    correo = input("Nombre de usuario: ").strip().lower()
    password = leer_password("Contraseña (mínimo 4 caracteres): ")
    repetida = leer_password("Repita contraseña: ")

    if password != repetida:
        print("Las contraseñas no coinciden. No se creó la cuenta.")
        return

    try:
        ServicioAutenticacion().crear_administrador(nombre, correo, password)
        print(f"Administrador '{correo}' creado correctamente.")
    except ValueError as err:
        print(f"Error: {err}")
    except Exception as err:
        print(f"No se pudo crear el administrador: {err}")


if __name__ == "__main__":
    main()
