from datetime import date
import json
import urllib.error
import urllib.request

from persistencia.asignacion_dao import AsignacionProyectoDAO
from persistencia.departamento_dao import DepartamentoDAO
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.proyecto_dao import ProyectoDAO
from persistencia.usuario_dao import UsuarioDAO
from presentacion.entrada import leer_con_valor, leer_password
from servicios.autenticacion import ServicioAutenticacion
from servicios.gestion_tiempo import PermisoDenegado, ServicioGestionTiempo


class MenuEmpleado:
    def __init__(self, empleado_id: int, usuario=None, servicio_autenticacion=None) -> None:
        self.empleado_id = empleado_id
        self.usuario = usuario
        self.servicio_autenticacion = servicio_autenticacion or ServicioAutenticacion()
        self.servicio_tiempo = ServicioGestionTiempo()

    @staticmethod
    def _leer_texto(mensaje: str, permitir_vacio: bool = False) -> str:
        while True:
            valor = input(mensaje).strip()
            if valor or permitir_vacio:
                return valor
            print("El campo no puede quedar vacío.")

    @staticmethod
    def _leer_entero(mensaje: str) -> int:
        while True:
            texto = input(mensaje).strip()
            try:
                return int(texto)
            except ValueError:
                print("Ingresa un número entero válido.")

    @staticmethod
    def _leer_flotante(mensaje: str) -> float:
        while True:
            texto = input(mensaje).strip().replace(",", ".")
            try:
                return float(texto)
            except ValueError:
                print("Ingresa un número válido.")

    @staticmethod
    def _leer_fecha_opcional(mensaje: str) -> date | None:
        while True:
            texto = input(mensaje).strip()
            if not texto:
                return None
            try:
                return date.fromisoformat(texto)
            except ValueError:
                print("Usa el formato YYYY-MM-DD o deja vacío.")

    def iniciar(self) -> None:
        while True:
            print("\n--- MENÚ EMPLEADO ---")
            print("1. Mi perfil")
            print("2. Editar perfil")
            print("3. Registro de tiempo")
            print("4. Indicadores Económicos (API)")
            print("5. Cambiar contraseña")
            print("0. Salir")
            opcion = input("Selecciona una opción: ").strip()

            if opcion == "1":
                self._ver_perfil()
            elif opcion == "2":
                self._editar_perfil()
            elif opcion == "3":
                self._menu_registro_tiempo()
            elif opcion == "4":
                self._consultar_api()
            elif opcion == "5":
                self._cambiar_password()
            elif opcion == "0":
                print("Cerrando sesión...")
                break
            else:
                print("Opción no válida.")

    def _ver_perfil(self) -> None:
        emp = EmpleadoDAO.buscar_por_id(self.empleado_id)
        if emp is None:
            print("No se encontró tu ficha de empleado.")
            return
        print("\n=== MI PERFIL ===")
        print(f"ID: {emp.id}")
        print(f"Nombre: {emp.nombre}")
        print(f"Correo: {emp.correo}")
        print(f"Salario: {emp.salario}")
        print(f"Fecha inicio contrato: {emp.fecha_inicio_contrato}")

        nombre_depto = "Sin departamento"
        if emp.departamento_id is not None:
            for d in DepartamentoDAO.listar():
                if d.id == emp.departamento_id:
                    nombre_depto = d.nombre
        print(f"Departamento: {nombre_depto}")

        proyectos = AsignacionProyectoDAO.proyectos_de_empleado(emp.id)
        if proyectos:
            print("Proyectos asignados:")
            for p in proyectos:
                print(f"  - {p.nombre_proyecto}")
        else:
            print("Proyectos asignados: ninguno")

    def _editar_perfil(self) -> None:
        emp = EmpleadoDAO.buscar_por_id(self.empleado_id)
        if emp is None:
            print("No se encontró tu ficha de empleado.")
            return
        try:
            print("\n=== EDITAR PERFIL ===")
            nuevo_nombre = leer_con_valor("Nombre del empleado: ", emp.nombre)
            nuevo_usuario = leer_con_valor("Nombre de usuario: ", emp.correo).lower()

            correo_anterior = emp.correo
            if nuevo_usuario and nuevo_usuario != correo_anterior:
                if "@" not in nuevo_usuario or "." not in nuevo_usuario.split("@")[-1]:
                    print("El nombre de usuario debe ser un correo electrónico válido.")
                    return
                otro_empleado = EmpleadoDAO.buscar_por_correo(nuevo_usuario)
                if UsuarioDAO.buscar_por_usuario(nuevo_usuario) is not None or (
                    otro_empleado is not None and otro_empleado.id != emp.id
                ):
                    print("Ese usuario ya está en uso.")
                    return

            if nuevo_nombre:
                emp.nombre = nuevo_nombre
            if nuevo_usuario:
                emp.correo = nuevo_usuario
            EmpleadoDAO.actualizar(emp)

            # El correo es el usuario para iniciar sesión: se actualiza también la cuenta.
            usuario = self._obtener_usuario()
            if usuario is not None and emp.correo != correo_anterior:
                UsuarioDAO.actualizar_nombre_usuario(usuario.id, emp.correo)
                usuario.nombre_usuario = emp.correo
            print("Perfil actualizado correctamente.")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error al actualizar perfil: {err}")

    def _obtener_usuario(self):
        if self.usuario is None:
            self.usuario = UsuarioDAO.buscar_por_empleado_id(self.empleado_id)
        return self.usuario

    def _cambiar_password(self) -> None:
        usuario = self._obtener_usuario()
        if usuario is None:
            print("No se encontró tu cuenta de usuario.")
            return

        print("\n=== CAMBIAR CONTRASEÑA ===")
        nueva = leer_password("Nueva contraseña: ")
        repetida = leer_password("Repita contraseña: ")

        if nueva != repetida:
            print("Las contraseñas no coinciden. No se realizaron cambios.")
            return

        try:
            self.servicio_autenticacion.cambiar_password(usuario.id, nueva)
            print("Contraseña actualizada correctamente.")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error al cambiar la contraseña: {err}")

    def _menu_registro_tiempo(self) -> None:
        while True:
            print("\n[REGISTRO DE TIEMPO]")
            print("1. Registrar horas")
            print("2. Ver mis registros (estado y motivo de rechazo)")
            print("3. Corregir un registro rechazado y reenviarlo")
            print("0. Volver")
            op = input("Opción: ").strip()
            if op == "1":
                self._registrar_tiempo()
            elif op == "2":
                self._ver_mis_registros()
            elif op == "3":
                self._corregir_rechazado()
            elif op == "0":
                break
            else:
                print("Opción no válida.")

    def _registrar_tiempo(self) -> None:
        try:
            # Solo se muestran los proyectos asignados que siguen activos.
            proyectos = [
                p for p in AsignacionProyectoDAO.proyectos_de_empleado(self.empleado_id)
                if not p.esta_cerrado
            ]
            if not proyectos:
                print("No tienes proyectos activos asignados. Pide a un administrador que te asigne uno.")
                return

            print("\n=== MIS PROYECTOS ACTIVOS ===")
            for p in proyectos:
                print(f"  {p.id}. {p.nombre_proyecto}")

            id_proyecto = self._leer_entero("ID del proyecto: ")
            if id_proyecto not in {p.id for p in proyectos}:
                print("Ese proyecto no está en tu lista de proyectos activos asignados.")
                return
            fecha_reg = self._leer_fecha_opcional("Fecha (YYYY-MM-DD, vacío = hoy): ") or date.today()
            horas = self._leer_flotante("Horas trabajadas: ")
            tareas = self._leer_texto("Descripción de tareas: ")

            # El servicio vuelve a comprobar permisos y estado del proyecto justo antes de guardar.
            reg = self.servicio_tiempo.registrar_tiempo(
                self._obtener_usuario(), id_proyecto, fecha_reg, horas, tareas
            )
            print(f"Registro de tiempo guardado (ID {reg.id}). Queda pendiente de aprobación.")
        except PermisoDenegado as err:
            print(f"Permiso denegado: {err}")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error al guardar registro: {err}")

    def _corregir_rechazado(self) -> None:
        try:
            usuario = self._obtener_usuario()
            rechazados = self.servicio_tiempo.mis_rechazados_corregibles(usuario)
            if not rechazados:
                print("No tienes registros rechazados que puedas corregir.")
                return
            nombres = {p.id: p.nombre_proyecto for p in ProyectoDAO.listar()}
            print("\n=== MIS REGISTROS RECHAZADOS ===")
            for r in rechazados:
                print(
                    f"  ID {r.id} | [{nombres.get(r.proyecto_id, '?')}] {r.fecha.isoformat()} | "
                    f"{r.horas_trabajadas} h | {r.descripcion_de_tareas}"
                )
                print(f"      Motivo del rechazo: {r.motivo_rechazo}")

            id_reg = self._leer_entero("ID del registro a corregir (0 = volver): ")
            if id_reg == 0:
                return
            registro = next((r for r in rechazados if r.id == id_reg), None)
            if registro is None:
                print("Ese ID no está en tu lista de registros rechazados.")
                return

            print("Corrige los datos (se muestran los valores actuales):")
            fecha_txt = leer_con_valor("Fecha (YYYY-MM-DD): ", registro.fecha.isoformat())
            horas_txt = leer_con_valor("Horas trabajadas: ", str(registro.horas_trabajadas))
            tareas = leer_con_valor("Descripción de tareas: ", registro.descripcion_de_tareas)
            try:
                fecha = date.fromisoformat(fecha_txt.strip())
            except ValueError:
                print("Fecha no válida. Usa el formato YYYY-MM-DD.")
                return
            try:
                horas = float(horas_txt.strip().replace(",", "."))
            except ValueError:
                print("Las horas deben ser un número.")
                return

            self.servicio_tiempo.corregir_rechazado(usuario, id_reg, fecha, horas, tareas)
            print(f"Registro {id_reg} corregido y reenviado. Queda pendiente de aprobación.")
        except PermisoDenegado as err:
            print(f"Permiso denegado: {err}")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error al corregir registro: {err}")

    def _ver_mis_registros(self) -> None:
        try:
            registros = self.servicio_tiempo.mis_registros(self._obtener_usuario())
        except PermisoDenegado as err:
            print(f"Permiso denegado: {err}")
            return
        if not registros:
            print("Aún no tienes registros de tiempo.")
            return
        nombres = {p.id: p.nombre_proyecto for p in ProyectoDAO.listar()}
        print("\n=== MIS REGISTROS DE TIEMPO ===")
        for r in registros:
            print(f"[{nombres.get(r.proyecto_id, 'Proyecto eliminado')}] {r.mostrar_resumen()}")

    def _consultar_api(self) -> None:
        url = "https://mindicador.cl/api"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "EcoTechApp/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            uf = data.get("uf", {}).get("valor")
            dolar = data.get("dolar", {}).get("valor")
            print("\n=== INDICADORES ECONÓMICOS (API) ===")
            print(f"UF: {uf} | Dólar observado: {dolar}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            print(f"No se pudo consultar la API externa: {err}")