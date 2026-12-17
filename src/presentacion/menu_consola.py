from datetime import date

from dominio.departamento import Departamento
from dominio.empleado import Empleado
from dominio.proyecto import Proyecto
from dominio.registro_tiempo import RegistroTiempo
from persistencia.asignacion_proyecto_dao import AsignacionProyectoDAO
from persistencia.departamento_dao import DepartamentoDAO
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.proyecto_dao import ProyectoDAO
from persistencia.registro_tiempo_dao import RegistroTiempoDAO
from presentacion.entrada import leer_password
from presentacion.menu_empleado import MenuEmpleado
from servicios.autenticacion import ServicioAutenticacion


class MenuConsola:
    def __init__(self) -> None:
        self.servicio_autenticacion = ServicioAutenticacion()
        self.usuario_empleado_id: int | None = None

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

    @staticmethod
    def _validar_nombre_registro(nombre: str) -> str:
        nombre_limpio = " ".join(nombre.strip().split())
        if not nombre_limpio:
            raise ValueError("El nombre no puede quedar vacío.")
        if len(nombre_limpio) > 50:
            raise ValueError("El nombre no puede superar los 50 caracteres.")

        max_consecutivos = 2
        consecutivos = 1
        anterior = ""
        for ch in nombre_limpio.lower():
            if ch == anterior and ch != " ":
                consecutivos += 1
                if consecutivos > max_consecutivos:
                    raise ValueError(
                        "El nombre no puede tener tantas letras repetidas consecutivamente."
                    )
            else:
                consecutivos = 1
                anterior = ch

        sin_espacios = nombre_limpio.lower().replace(" ", "")
        if len(set(sin_espacios)) < 2:
            raise ValueError("El nombre no puede repetir el mismo carácter todo el tiempo.")

        return nombre_limpio

    def _registrar_usuario(self) -> None:
        print("\n=== REGISTRO DE USUARIO ===")
        while True:
            nombre_ingresado = self._leer_texto("Nombre: ")
            try:
                nombre = self._validar_nombre_registro(nombre_ingresado)
                break
            except ValueError as err:
                print(f"Nombre no válido: {err}")

        correo = self._leer_texto("Nombre de usuario: ").lower()
        if "@" not in correo or "." not in correo.split("@")[-1]:
            print("El nombre de usuario debe ser un correo electrónico válido.")
            return

        password = leer_password("Contraseña (mínimo 4 caracteres): ")
        if len(password) < 4:
            print("La contraseña debe tener al menos 4 caracteres.")
            return

        while True:
            print("Selecciona el rol:")
            print("1. Empleado")
            print("2. Administrador")
            op_rol = input("Opción (1 o 2): ").strip()
            if op_rol == "1":
                rol = "empleado"
                break
            if op_rol == "2":
                rol = "admin"
                break
            print("Ingresa 1 para Empleado o 2 para Administrador.")

        if rol == "admin":
            llave_valida = "ecotech_admin"
            intentos_restantes = 3
            autorizado = False

            while intentos_restantes > 0:
                llave = leer_password("Ingrese llave de administrador: ").strip()
                if llave == llave_valida:
                    autorizado = True
                    break
                intentos_restantes -= 1
                print("Llave incorrecta.")

            if not autorizado:
                print("Se agotaron los intentos")
                return

        try:
            self.servicio_autenticacion.registrar_por_correo(
                correo=correo,
                password=password,
                rol=rol,
                nombre=nombre,
            )
            print(f"Registro completado como '{rol}'.")
            print("Ahora puedes iniciar sesión con tu nombre de usuario y tu contraseña.")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"No se pudo registrar el usuario: {err}")

    def iniciar_login(self):
        while True:
            print("\n=== ACCESO AL SISTEMA ===")
            print("1. Iniciar sesión")
            print("0. Salir")
            opcion = input("Selecciona una opción: ").strip()

            if opcion == "1":
                correo = self._leer_texto("Nombre de usuario: ").lower()
                password = leer_password("Contraseña: ")

                usuario = self.servicio_autenticacion.iniciar_sesion(correo, password)
                if usuario is None:
                    print("Nombre de usuario o contraseña incorrectos. Intenta de nuevo.")
                    continue

                rol_legible = "Administrador" if usuario.rol == "admin" else "Empleado"
                print(f"Sesión iniciada como {rol_legible} ({correo}).")
                return usuario

            elif opcion == "0":
                return None

            else:
                print("Opción no válida.")

    def ejecutar(self) -> None:
        usuario = self.iniciar_login()
        if not usuario:
            return

        self.usuario_empleado_id = getattr(usuario, "empleado_id", None)
        rol = getattr(usuario, "rol", "empleado").lower()
        if rol == "admin":
            self._menu_admin()
        else:
            MenuEmpleado(
                usuario.empleado_id,
                usuario=usuario,
                servicio_autenticacion=self.servicio_autenticacion,
            ).iniciar()

    # ==================== CAMINO ADMIN ====================
    def _menu_admin(self) -> None:
        while True:
            print("\n--- MENÚ ADMINISTRADOR ---")
            print("1. Menu de Empleados")
            print("2. Menu de Departamentos")
            print("3. Menu de Proyectos")
            print("4. Revisar registros de tiempo")
            print("5. Cerrar proyecto")
            print("6. Registrar usuario (empleado o administrador)")
            print("7. Asignar empleado a departamento / proyecto")
            print("0. Salir")
            opcion = input("Selecciona una opción: ").strip()

            if opcion == "1":
                self._crud_empleados()
            elif opcion == "2":
                self._crud_departamentos()
            elif opcion == "3":
                self._crud_proyectos()
            elif opcion == "4":
                self._revisar_registros_tiempo()
            elif opcion == "5":
                self._cerrar_proyecto()
            elif opcion == "6":
                # Solo un administrador con sesión iniciada puede registrar usuarios.
                self._registrar_usuario()
            elif opcion == "7":
                self._asignaciones()
            elif opcion == "0":
                print("Cerrando sesión...")
                break
            else:
                print("Opción no válida.")

    def _crud_empleados(self) -> None:
        while True:
            print("\n[CRUD EMPLEADOS]")
            print("1. Crear empleado")
            print("2. Listar empleados")
            print("3. Buscar empleado por ID")
            print("4. Actualizar empleado")
            print("5. Eliminar empleado")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "1":
                    nombre = self._leer_texto("Nombre: ")
                    correo = self._leer_texto("Correo: ")
                    salario = self._leer_flotante("Salario: ")
                    fecha_ini = self._leer_fecha_opcional("Fecha inicio (YYYY-MM-DD, opcional): ")
                    emp = Empleado(
                        nombre=nombre,
                        correo=correo,
                        salario=salario,
                        fecha_inicio_contrato=fecha_ini,
                    )
                    EmpleadoDAO.insertar(emp)
                    print(f"Empleado creado con ID {emp.id}.")
                elif op == "2":
                    empleados = EmpleadoDAO.listar()
                    if not empleados:
                        print("No hay empleados registrados.")
                    for e in empleados:
                        print(f"ID: {e.id} | {e.nombre} | {e.correo} | Salario: {e.salario}")
                elif op == "3":
                    id_emp = self._leer_entero("ID empleado: ")
                    e = EmpleadoDAO.buscar_por_id(id_emp)
                    if e is None:
                        print("Empleado no encontrado.")
                    else:
                        print(f"ID: {e.id} | Nombre: {e.nombre} | Correo: {e.correo} | Salario: {e.salario}")
                elif op == "4":
                    id_emp = self._leer_entero("ID empleado a actualizar: ")
                    e = EmpleadoDAO.buscar_por_id(id_emp)
                    if e is None:
                        print("Empleado no encontrado.")
                        continue
                    e.nombre = self._leer_texto("Nuevo nombre: ")
                    e.correo = self._leer_texto("Nuevo correo: ")
                    e.salario = self._leer_flotante("Nuevo salario: ")
                    EmpleadoDAO.actualizar(e)
                    print("Empleado actualizado.")
                elif op == "5":
                    id_emp = self._leer_entero("ID empleado a eliminar: ")
                    eliminados = EmpleadoDAO.eliminar(id_emp)
                    print("Empleado eliminado." if eliminados else "No existía ese ID.")
                elif op == "0":
                    break
                else:
                    print("Opción no válida.")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")

    def _crud_departamentos(self) -> None:
        while True:
            print("\n[CRUD DEPARTAMENTOS]")
            print("1. Crear departamento")
            print("2. Listar departamentos")
            print("3. Buscar departamento por ID")
            print("4. Actualizar departamento")
            print("5. Eliminar departamento")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "1":
                    nombre = self._leer_texto("Nombre del departamento: ")
                    depto = Departamento(nombre=nombre)
                    DepartamentoDAO.insertar(depto)
                    print(f"Departamento creado con ID {depto.id}.")
                elif op == "2":
                    deptos = DepartamentoDAO.listar()
                    if not deptos:
                        print("No hay departamentos registrados.")
                    for d in deptos:
                        print(f"ID: {d.id} | Nombre: {d.nombre}")
                elif op == "3":
                    id_d = self._leer_entero("ID departamento: ")
                    d = DepartamentoDAO.buscar_con_empleados(id_d)
                    if d is None:
                        print("Departamento no encontrado.")
                    else:
                        print(f"ID: {d.id} | Nombre: {d.nombre} | Empleados: {len(d.empleados)}")
                elif op == "4":
                    id_d = self._leer_entero("ID departamento a actualizar: ")
                    d = DepartamentoDAO.buscar_con_empleados(id_d)
                    if d is None:
                        print("Departamento no encontrado.")
                        continue
                    d.nombre = self._leer_texto("Nuevo nombre: ")
                    DepartamentoDAO.actualizar(d)
                    print("Departamento actualizado.")
                elif op == "5":
                    id_d = self._leer_entero("ID departamento a eliminar: ")
                    eliminados = DepartamentoDAO.eliminar(id_d)
                    print("Departamento eliminado." if eliminados else "No existía ese ID.")
                elif op == "0":
                    break
                else:
                    print("Opción no válida.")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")

    def _crud_proyectos(self) -> None:
        while True:
            print("\n[CRUD PROYECTOS]")
            print("1. Crear proyecto")
            print("2. Listar proyectos")
            print("3. Buscar proyecto por ID")
            print("4. Actualizar proyecto")
            print("5. Eliminar proyecto")
            print("6. Asignar proyecto")
            print("7. Proyectos asignados")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "1":
                    nombre = self._leer_texto("Nombre del proyecto: ")
                    desc = self._leer_texto("Descripción: ", permitir_vacio=True)
                    fecha_ini = self._leer_fecha_opcional("Fecha inicio (YYYY-MM-DD, opcional): ")
                    proy = Proyecto(
                        nombre_proyecto=nombre,
                        descripcion=desc,
                        fecha_de_inicio=fecha_ini,
                    )
                    ProyectoDAO.insertar(proy)
                    print(f"Proyecto creado con ID {proy.id}.")
                elif op == "2":
                    proyectos = ProyectoDAO.listar()
                    if not proyectos:
                        print("No hay proyectos registrados.")
                    for p in proyectos:
                        print(p.mostrar_informaciones())
                elif op == "3":
                    id_p = self._leer_entero("ID proyecto: ")
                    p = ProyectoDAO.buscar_por_id(id_p)
                    print(p.mostrar_informaciones() if p else "Proyecto no encontrado.")
                elif op == "4":
                    id_p = self._leer_entero("ID proyecto a actualizar: ")
                    p = ProyectoDAO.buscar_por_id(id_p)
                    if p is None:
                        print("Proyecto no encontrado.")
                        continue
                    if p.esta_cerrado():
                        print("El proyecto está cerrado (solo lectura); no se puede modificar.")
                        continue
                    p.nombre_proyecto = self._leer_texto("Nuevo nombre: ")
                    p.descripcion = self._leer_texto("Nueva descripción: ", permitir_vacio=True)
                    p.fecha_de_inicio = self._leer_fecha_opcional("Nueva fecha inicio (YYYY-MM-DD, opcional): ")
                    ProyectoDAO.actualizar(p)
                    print("Proyecto actualizado.")
                elif op == "5":
                    id_p = self._leer_entero("ID proyecto a eliminar: ")
                    eliminados = ProyectoDAO.eliminar(id_p)
                    print("Proyecto eliminado." if eliminados else "No existía ese ID.")
                elif op == "6":
                    self._asignar_proyecto()
                elif op == "7":
                    self._ver_proyectos_asignados()
                elif op == "0":
                    break
                else:
                    print("Opción no válida.")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")

    def _asignar_proyecto(self) -> None:
        proyectos = ProyectoDAO.listar()
        if not proyectos:
            print("No hay proyectos registrados.")
            return

        empleados = EmpleadoDAO.listar()
        if not empleados:
            print("No hay empleados registrados.")
            return

        print("\n--- Proyectos disponibles ---")
        for p in proyectos:
            print(f"ID: {p.id} | {p.nombre_proyecto}")

        id_p = self._leer_entero("ID del proyecto a asignar: ")
        proyecto = ProyectoDAO.buscar_por_id(id_p)
        if proyecto is None:
            print("Proyecto no encontrado.")
            return
        if proyecto.esta_cerrado():
            print("El proyecto está cerrado; no se pueden asignar empleados.")
            return

        print("\n--- Empleados disponibles ---")
        for e in empleados:
            print(f"ID: {e.id} | {e.nombre} ({e.correo})")

        ids_texto = self._leer_texto(
            "ID(s) de empleado(s) separados por coma (ej. 1 o 1, 2, 3): "
        )
        partes = [x.strip() for x in ids_texto.split(",") if x.strip()]
        if not partes:
            print("Debes ingresar al menos un ID de empleado.")
            return

        ids_empleados: list[int] = []
        for parte in partes:
            try:
                emp_id = int(parte)
            except ValueError:
                print(f"'{parte}' no es un ID válido.")
                return
            if emp_id not in ids_empleados:
                ids_empleados.append(emp_id)

        for emp_id in ids_empleados:
            emp = EmpleadoDAO.buscar_por_id(emp_id)
            if emp is None:
                print(f"No existe un empleado con ID {emp_id}. No se realizaron asignaciones.")
                return

        asignados = 0
        ya_asignados = 0
        for emp_id in ids_empleados:
            if AsignacionProyectoDAO.asignar_empleado(id_p, emp_id):
                asignados += 1
            else:
                ya_asignados += 1

        print(
            f"Proceso completado. Nuevas asignaciones: {asignados}"
            + (f" | Ya asignados previamente: {ya_asignados}." if ya_asignados else ".")
        )

    # ==================== ASIGNACIONES DE EMPLEADOS ====================
    @staticmethod
    def _nombre_departamento(departamento_id: int | None) -> str:
        if departamento_id is None:
            return "Sin departamento"
        for d in DepartamentoDAO.listar():
            if d.id == departamento_id:
                return d.nombre
        return "Sin departamento"

    def _elegir_empleado(self):
        empleados = EmpleadoDAO.listar()
        if not empleados:
            print("No hay empleados registrados.")
            return None
        print("\n--- Empleados ---")
        for e in empleados:
            print(f"ID: {e.id} | {e.nombre} ({e.correo})")
        emp = EmpleadoDAO.buscar_por_id(self._leer_entero("ID del empleado: "))
        if emp is None:
            print("No existe un empleado con ese ID.")
        return emp

    def _asignaciones(self) -> None:
        while True:
            print("\n[ASIGNACIONES DE EMPLEADOS]")
            print("1. Asignar empleado a un departamento")
            print("2. Quitar empleado de su departamento")
            print("3. Asignar empleado(s) a un proyecto")
            print("4. Quitar empleado de un proyecto")
            print("5. Ver departamento y proyectos de un empleado")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "1":
                    self._asignar_departamento()
                elif op == "2":
                    self._quitar_departamento()
                elif op == "3":
                    self._asignar_proyecto()
                elif op == "4":
                    self._quitar_de_proyecto()
                elif op == "5":
                    self._ver_asignaciones_empleado()
                elif op == "0":
                    break
                else:
                    print("Opción no válida.")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")

    def _asignar_departamento(self) -> None:
        deptos = DepartamentoDAO.listar()
        if not deptos:
            print("No hay departamentos. Créalos primero en 'Menu de Departamentos'.")
            return
        emp = self._elegir_empleado()
        if emp is None:
            return
        print("\n--- Departamentos ---")
        for d in deptos:
            print(f"ID: {d.id} | {d.nombre}")
        id_d = self._leer_entero("ID del departamento: ")
        depto = next((d for d in deptos if d.id == id_d), None)
        if depto is None:
            print("No existe un departamento con ese ID.")
            return
        actual = EmpleadoDAO.obtener_departamento_id(emp.id)
        if actual == depto.id:
            print(f"{emp.nombre} ya pertenece al departamento '{depto.nombre}'.")
            return
        EmpleadoDAO.asignar_departamento(emp.id, depto.id)
        if actual is None:
            print(f"{emp.nombre} fue asignado/a al departamento '{depto.nombre}'.")
        else:
            print(
                f"{emp.nombre} fue cambiado/a de '{self._nombre_departamento(actual)}' "
                f"a '{depto.nombre}'."
            )

    def _quitar_departamento(self) -> None:
        emp = self._elegir_empleado()
        if emp is None:
            return
        actual = EmpleadoDAO.obtener_departamento_id(emp.id)
        if actual is None:
            print(f"{emp.nombre} no tiene departamento asignado.")
            return
        EmpleadoDAO.asignar_departamento(emp.id, None)
        print(f"Se quitó a {emp.nombre} del departamento '{self._nombre_departamento(actual)}'.")

    def _quitar_de_proyecto(self) -> None:
        emp = self._elegir_empleado()
        if emp is None:
            return
        proyectos = AsignacionProyectoDAO.proyectos_de_empleado(emp.id)
        if not proyectos:
            print(f"{emp.nombre} no tiene proyectos asignados.")
            return
        print(f"\n--- Proyectos de {emp.nombre} ---")
        for p in proyectos:
            estado = "Cerrado" if p.esta_cerrado() else "Activo"
            print(f"ID: {p.id} | {p.nombre_proyecto} ({estado})")
        id_p = self._leer_entero("ID del proyecto: ")
        proyecto = next((p for p in proyectos if p.id == id_p), None)
        if proyecto is None:
            print("Ese proyecto no está en la lista del empleado.")
            return
        if proyecto.esta_cerrado():
            print("El proyecto está cerrado (solo lectura); no se pueden quitar empleados.")
            return
        AsignacionProyectoDAO.quitar_empleado(proyecto.id, emp.id)
        print(f"Se quitó a {emp.nombre} del proyecto '{proyecto.nombre_proyecto}'.")

    def _ver_asignaciones_empleado(self) -> None:
        emp = self._elegir_empleado()
        if emp is None:
            return
        print(f"\n=== ASIGNACIONES DE {emp.nombre.upper()} ===")
        depto_id = EmpleadoDAO.obtener_departamento_id(emp.id)
        print(f"Departamento: {self._nombre_departamento(depto_id)}")
        proyectos = AsignacionProyectoDAO.proyectos_de_empleado(emp.id)
        if not proyectos:
            print("Proyectos: ninguno")
            return
        print("Proyectos:")
        for p in proyectos:
            estado = "Cerrado" if p.esta_cerrado() else "Activo"
            print(f"  - {p.nombre_proyecto} (ID {p.id}, {estado})")

    def _ver_proyectos_asignados(self) -> None:
        asignaciones = AsignacionProyectoDAO.listar_proyectos_con_empleados()
        if not asignaciones:
            print("No hay proyectos asignados a empleados.")
            return

        print("\n=== PROYECTOS ASIGNADOS ===")
        for item in asignaciones:
            print(
                f"Proyecto ID: {item['proyecto_id']} | {item['nombre_proyecto']} "
                f"(Estado: {item['estado_proyecto']})"
            )
            for emp in item["empleados"]:
                print(f"   - Empleado ID: {emp['id']} | {emp['nombre']} ({emp['correo']})")

    def _revisar_registros_tiempo(self) -> None:
        try:
            id_p = self._leer_entero("ID del proyecto a revisar: ")
            proyecto = ProyectoDAO.buscar_por_id(id_p)
            if proyecto is None:
                print("Proyecto no encontrado.")
                return
            if proyecto.esta_cerrado():
                print("El proyecto está cerrado; no se permiten revisiones.")
                return

            pendientes = RegistroTiempoDAO.listar_pendientes_por_proyecto(id_p)
            if not pendientes:
                print("No hay registros pendientes en este proyecto.")
                return

            for r in pendientes:
                print(
                    f"ID: {r.id} | Empleado ID: {r.empleado_id} | Fecha: {r.fecha.isoformat()} | "
                    f"Horas: {r.horas_trabajadas} | Tareas: {r.descripcion_de_tareas}"
                )

            id_reg = self._leer_entero("ID del registro a revisar (0 para cancelar): ")
            if id_reg == 0:
                return

            registro = RegistroTiempoDAO.buscar_por_id(id_reg)
            if registro is None or registro.proyecto_id != id_p:
                print("Registro no encontrado en este proyecto.")
                return

            print("1. Aprobar")
            print("2. Rechazar (requiere motivo)")
            accion = input("Opción: ").strip()

            admin_id = self.usuario_empleado_id
            if accion == "1":
                registro.aprobar(revisado_por_id=admin_id)
                RegistroTiempoDAO.actualizar(registro)
                print("Registro aprobado.")
            elif accion == "2":
                motivo = self._leer_texto("Motivo de rechazo: ")
                registro.rechazar(motivo=motivo, revisado_por_id=admin_id)
                RegistroTiempoDAO.actualizar(registro)
                print("Registro rechazado.")
            else:
                print("Opción no válida.")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error al revisar registro: {err}")

    def _cerrar_proyecto(self) -> None:
        try:
            id_p = self._leer_entero("ID del proyecto a cerrar: ")
            proyecto = ProyectoDAO.buscar_por_id(id_p)
            if proyecto is None:
                print("Proyecto no encontrado.")
                return
            if proyecto.esta_cerrado():
                print("El proyecto ya está cerrado.")
                return

            registros = RegistroTiempoDAO.listar_por_proyecto(id_p)
            hay_pendientes = any(r.esta_pendiente() for r in registros)
            if hay_pendientes:
                print("Cierre rechazado: existen registros en estado pendiente. El proyecto sigue activo.")
                return

            from dominio.reporte import calcular_resumen_horas_aprobadas

            resumen = calcular_resumen_horas_aprobadas(registros)
            proyecto.cerrar()
            ProyectoDAO.actualizar(proyecto)

            print("Proyecto cerrado correctamente (solo lectura).")
            print("Resumen de horas aprobadas por empleado:", resumen["por_empleado"])
            print("Total general de horas aprobadas:", resumen["total_horas"])
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error al cerrar proyecto: {err}")