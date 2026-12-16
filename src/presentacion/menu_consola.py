from datetime import date

from dominio.departamento import Departamento
from dominio.empleado import Empleado
from dominio.proyecto import Proyecto
from persistencia.asignacion_dao import AsignacionProyectoDAO
from persistencia.departamento_dao import DepartamentoDAO
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.proyecto_dao import ProyectoDAO
from presentacion.entrada import leer_password
from presentacion.menu_empleado import MenuEmpleado
from persistencia.usuario_dao import UsuarioDAO
from servicios.autenticacion import ServicioAutenticacion, es_administrador_autorizado
from servicios.gestion_tiempo import PermisoDenegado, ServicioGestionTiempo


class MenuConsola:
    def __init__(self) -> None:
        self.servicio_autenticacion = ServicioAutenticacion()
        self.servicio_tiempo = ServicioGestionTiempo()
        self.usuario = None  # usuario con la sesión iniciada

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

    # ==================== CUENTAS DE ACCESO (solo administrador) ====================
    @staticmethod
    def _pedir_password_nueva() -> str | None:
        password = leer_password("Contraseña (mínimo 4 caracteres): ")
        repetida = leer_password("Repita contraseña: ")
        if password != repetida:
            print("Las contraseñas no coinciden.")
            return None
        if len(password) < 4:
            print("La contraseña debe tener al menos 4 caracteres.")
            return None
        return password

    @staticmethod
    def _validar_nombre_usuario_libre(correo: str) -> bool:
        if "@" not in correo or "." not in correo.split("@")[-1]:
            print("El nombre de usuario debe ser un correo electrónico válido.")
            return False
        if UsuarioDAO.buscar_por_usuario(correo) is not None:
            print("Ya existe una cuenta con ese nombre de usuario.")
            return False
        if es_administrador_autorizado(correo):
            print("Ese nombre de usuario está reservado para un administrador.")
            return False
        return True

    def _crear_cuenta_para(self, emp, password: str) -> None:
        # Crea la cuenta de acceso (rol empleado) asociada a la ficha del empleado.
        self.servicio_autenticacion.registrar_por_correo(
            correo=emp.correo,
            password=password,
            empleado_id=emp.id,
        )
        print(f"Cuenta de acceso creada. Usuario: {emp.correo}")

    def iniciar_login(self):
        while True:
            print("\n=== ACCESO AL SISTEMA ===")
            print("1. Iniciar sesión")
            print("0. Salir")
            opcion = input("Selecciona una opción: ").strip()

            if opcion == "1":
                correo = self._leer_texto("Correo electrónico: ").lower()
                password = leer_password("Contraseña: ")

                usuario = self.servicio_autenticacion.iniciar_sesion(correo, password)
                if usuario is None:
                    print("Correo electrónico o contraseña incorrectos. Intenta de nuevo.")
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
        self.usuario = usuario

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
            print("1. CRUD Empleados")
            print("2. CRUD Departamentos")
            print("3. CRUD Proyectos")
            print("4. Asignar departamento / proyectos a empleados")
            print("5. Revisar registros de tiempo (aprobar / rechazar)")
            print("6. Cerrar proyecto")
            print("7. Ver resumen de horas de un proyecto")
            print("0. Salir")
            opcion = input("Selecciona una opción: ").strip()

            if opcion == "1":
                self._crud_empleados()
            elif opcion == "2":
                self._crud_departamentos()
            elif opcion == "3":
                self._crud_proyectos()
            elif opcion == "4":
                self._asignaciones()
            elif opcion == "5":
                self._revisar_registros()
            elif opcion == "6":
                self._cerrar_proyecto()
            elif opcion == "7":
                self._ver_resumen_proyecto()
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
            print("6. Crear cuenta de acceso a un empleado existente")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "1":
                    print("\n=== NUEVO EMPLEADO ===")
                    nombre = self._leer_texto("Nombre: ")
                    correo = self._leer_texto("Nombre de usuario (correo): ").lower()
                    if not self._validar_nombre_usuario_libre(correo):
                        continue
                    if EmpleadoDAO.buscar_por_correo(correo) is not None:
                        print("Ya existe un empleado con ese correo. Usa la opción 6 para darle acceso.")
                        continue
                    salario = self._leer_flotante("Salario: ")
                    fecha_ini = self._leer_fecha_opcional("Fecha inicio (YYYY-MM-DD, opcional): ")
                    password = self._pedir_password_nueva()
                    if password is None:
                        print("No se creó el empleado.")
                        continue
                    emp = Empleado(
                        nombre=nombre,
                        correo=correo,
                        salario=salario,
                        fecha_inicio_contrato=fecha_ini,
                    )
                    EmpleadoDAO.insertar(emp)
                    print(f"Empleado creado con ID {emp.id}.")
                    self._crear_cuenta_para(emp, password)
                elif op == "6":
                    sin_cuenta = [
                        e for e in EmpleadoDAO.listar()
                        if UsuarioDAO.buscar_por_empleado_id(e.id) is None
                    ]
                    if not sin_cuenta:
                        print("Todos los empleados ya tienen cuenta de acceso.")
                        continue
                    print("\nEmpleados sin cuenta de acceso:")
                    for e in sin_cuenta:
                        print(f"  {e.id}. {e.nombre} ({e.correo})")
                    id_emp = self._leer_entero("ID del empleado: ")
                    emp = next((e for e in sin_cuenta if e.id == id_emp), None)
                    if emp is None:
                        print("Ese ID no está en la lista de empleados sin cuenta.")
                        continue
                    if not self._validar_nombre_usuario_libre(emp.correo):
                        continue
                    password = self._pedir_password_nueva()
                    if password is None:
                        print("No se creó la cuenta.")
                        continue
                    self._crear_cuenta_para(emp, password)
                elif op == "2":
                    empleados = EmpleadoDAO.listar()
                    if not empleados:
                        print("No hay empleados registrados.")
                    for e in empleados:
                        print(
                            f"ID: {e.id} | {e.nombre} | {e.correo} | Salario: {e.salario} | "
                            f"Departamento: {self._nombre_departamento(e.departamento_id)}"
                        )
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
                    # Si se borra la ficha de un administrador, su cuenta deja de poder iniciar sesión.
                    cuenta = UsuarioDAO.buscar_por_empleado_id(id_emp)
                    if cuenta is not None and cuenta.rol == "admin":
                        print("No se puede eliminar a un administrador: perdería el acceso al sistema.")
                        continue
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

    # ==================== ASIGNACIONES ====================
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
        print("\nEmpleados:")
        for e in empleados:
            print(f"  {e.id}. {e.nombre} ({e.correo})")
        emp = EmpleadoDAO.buscar_por_id(self._leer_entero("ID del empleado: "))
        if emp is None:
            print("No existe un empleado con ese ID.")
        return emp

    def _elegir_departamento(self):
        deptos = DepartamentoDAO.listar()
        if not deptos:
            print("No hay departamentos. Créalos primero en 'CRUD Departamentos'.")
            return None
        print("\nDepartamentos:")
        for d in deptos:
            print(f"  {d.id}. {d.nombre}")
        id_d = self._leer_entero("ID del departamento: ")
        for d in deptos:
            if d.id == id_d:
                return d
        print("No existe un departamento con ese ID.")
        return None

    def _elegir_proyecto(self, proyectos):
        if not proyectos:
            return None
        for p in proyectos:
            print(f"  {p.id}. {p.nombre_proyecto}")
        id_p = self._leer_entero("ID del proyecto: ")
        for p in proyectos:
            if p.id == id_p:
                return p
        print("No existe un proyecto con ese ID en la lista.")
        return None

    def _mostrar_asignaciones(self, emp) -> None:
        print(f"\n=== ASIGNACIONES DE {emp.nombre.upper()} ===")
        print(f"Departamento: {self._nombre_departamento(emp.departamento_id)}")
        proyectos = AsignacionProyectoDAO.proyectos_de_empleado(emp.id)
        if proyectos:
            print("Proyectos:")
            for p in proyectos:
                print(f"  - {p.nombre_proyecto} (ID {p.id})")
        else:
            print("Proyectos: ninguno")

    def _asignaciones(self) -> None:
        while True:
            print("\n[ASIGNACIONES]")
            print("1. Asignar departamento a un empleado")
            print("2. Quitar departamento a un empleado")
            print("3. Asignar proyecto a un empleado")
            print("4. Quitar proyecto a un empleado")
            print("5. Ver asignaciones de un empleado")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "0":
                    break
                if op not in ("1", "2", "3", "4", "5"):
                    print("Opción no válida.")
                    continue

                emp = self._elegir_empleado()
                if emp is None:
                    continue

                if op == "1":
                    depto = self._elegir_departamento()
                    if depto is not None:
                        EmpleadoDAO.asignar_departamento(emp.id, depto.id)
                        print(f"{emp.nombre} ahora pertenece al departamento '{depto.nombre}'.")

                elif op == "2":
                    if emp.departamento_id is None:
                        print(f"{emp.nombre} no tiene departamento asignado.")
                    else:
                        EmpleadoDAO.asignar_departamento(emp.id, None)
                        print(f"Se quitó el departamento a {emp.nombre}.")

                elif op == "3":
                    proyectos = [p for p in ProyectoDAO.listar() if not p.esta_cerrado]
                    if not proyectos:
                        print("No hay proyectos activos. Créalos primero en 'CRUD Proyectos'.")
                        continue
                    print("\nProyectos activos:")
                    proy = self._elegir_proyecto(proyectos)
                    if proy is not None:
                        self.servicio_tiempo.exigir_proyecto_modificable(self.usuario, proy.id)
                        if AsignacionProyectoDAO.asignar(emp.id, proy.id):
                            print(f"{emp.nombre} fue asignado/a al proyecto '{proy.nombre_proyecto}'.")
                        else:
                            print(f"{emp.nombre} ya estaba asignado/a a '{proy.nombre_proyecto}'.")

                elif op == "4":
                    proyectos = AsignacionProyectoDAO.proyectos_de_empleado(emp.id)
                    if not proyectos:
                        print(f"{emp.nombre} no tiene proyectos asignados.")
                        continue
                    print(f"\nProyectos de {emp.nombre}:")
                    proy = self._elegir_proyecto(proyectos)
                    if proy is not None:
                        # Un proyecto cerrado queda solo para consulta.
                        self.servicio_tiempo.exigir_proyecto_modificable(self.usuario, proy.id)
                        AsignacionProyectoDAO.quitar(emp.id, proy.id)
                        print(f"Se quitó a {emp.nombre} del proyecto '{proy.nombre_proyecto}'.")

                elif op == "5":
                    self._mostrar_asignaciones(emp)

            except PermisoDenegado as err:
                print(f"Permiso denegado: {err}")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")

    # ==================== REVISIÓN DE REGISTROS DE TIEMPO ====================
    @staticmethod
    def _describir_registro(r, nombres_emp: dict, nombres_proy: dict) -> str:
        return (
            f"ID {r.id} | {r.fecha.isoformat()} | {nombres_emp.get(r.empleado_id, 'Empleado eliminado')} | "
            f"{nombres_proy.get(r.proyecto_id, 'Proyecto eliminado')} | {r.horas_trabajadas} h | "
            f"{r.descripcion_de_tareas}"
        )

    def _revisar_registros(self) -> None:
        while True:
            print("\n[REVISIÓN DE REGISTROS DE TIEMPO]")
            print("1. Revisar registros pendientes (aprobar / rechazar)")
            print("2. Consultar registros rechazados y su motivo")
            print("0. Volver")
            op = input("Opción: ").strip()

            try:
                if op == "1":
                    self._revisar_pendientes()
                elif op == "2":
                    self._ver_rechazados()
                elif op == "0":
                    break
                else:
                    print("Opción no válida.")
            except PermisoDenegado as err:
                print(f"Permiso denegado: {err}")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")

    def _revisar_pendientes(self) -> None:
        pendientes = self.servicio_tiempo.registros_pendientes(self.usuario)
        if not pendientes:
            print("No hay registros pendientes de revisión.")
            return
        nombres_emp = {e.id: e.nombre for e in EmpleadoDAO.listar()}
        nombres_proy = {p.id: p.nombre_proyecto for p in ProyectoDAO.listar()}
        print("\n=== REGISTROS PENDIENTES ===")
        for r in pendientes:
            print(self._describir_registro(r, nombres_emp, nombres_proy))

        id_reg = self._leer_entero("ID del registro a revisar (0 = volver): ")
        if id_reg == 0:
            return
        if id_reg not in {r.id for r in pendientes}:
            print("Ese ID no está en la lista de registros pendientes.")
            return

        decision = input("¿Aprobar (A) o Rechazar (R)? ").strip().upper()
        if decision == "A":
            self.servicio_tiempo.aprobar(self.usuario, id_reg)
            print(f"Registro {id_reg} aprobado.")
        elif decision == "R":
            motivo = self._leer_texto("Motivo del rechazo (obligatorio): ")
            self.servicio_tiempo.rechazar(self.usuario, id_reg, motivo)
            print(f"Registro {id_reg} rechazado. Motivo guardado.")
        else:
            print("Opción no válida. El registro sigue pendiente.")

    def _ver_rechazados(self) -> None:
        rechazados = self.servicio_tiempo.registros_rechazados(self.usuario)
        if not rechazados:
            print("No hay registros rechazados.")
            return
        nombres_emp = {e.id: e.nombre for e in EmpleadoDAO.listar()}
        nombres_proy = {p.id: p.nombre_proyecto for p in ProyectoDAO.listar()}
        print("\n=== REGISTROS RECHAZADOS ===")
        for r in rechazados:
            print(self._describir_registro(r, nombres_emp, nombres_proy))
            fecha_rev = r.fecha_revision.isoformat() if r.fecha_revision else "-"
            print(f"    Motivo: {r.motivo_rechazo} | Rechazado por: {r.revisado_por} el {fecha_rev}")

    # ==================== CIERRE DE PROYECTO ====================
    def _cerrar_proyecto(self) -> None:
        try:
            activos = [p for p in ProyectoDAO.listar() if not p.esta_cerrado]
            if not activos:
                print("No hay proyectos activos para cerrar.")
                return
            print("\n=== CERRAR PROYECTO ===")
            proy = self._elegir_proyecto(activos)
            if proy is None:
                return

            pendientes = self.servicio_tiempo.pendientes_del_proyecto(self.usuario, proy.id)
            if pendientes:
                print(
                    f"No se puede cerrar '{proy.nombre_proyecto}': tiene {pendientes} registro(s) "
                    "pendiente(s). Apruébalos o recházalos primero en la opción 5."
                )
                return
            confirmar = input(
                f"¿Seguro que deseas cerrar '{proy.nombre_proyecto}'? Esta acción no se puede deshacer (s/n): "
            ).strip().lower()
            if confirmar != "s":
                print("Cierre cancelado.")
                return

            resumen = self.servicio_tiempo.cerrar_proyecto(self.usuario, proy.id)
            self._mostrar_resumen_cierre(resumen)
        except PermisoDenegado as err:
            print(f"Permiso denegado: {err}")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error en base de datos: {err}")

    def _ver_resumen_proyecto(self) -> None:
        try:
            proyectos = ProyectoDAO.listar()
            if not proyectos:
                print("No hay proyectos registrados.")
                return
            print("\n=== RESUMEN DE HORAS APROBADAS ===")
            for p in proyectos:
                print(f"  {p.id}. {p.nombre_proyecto} ({'Cerrado' if p.esta_cerrado else 'Activo'})")
            id_p = self._leer_entero("ID del proyecto: ")
            if id_p not in {p.id for p in proyectos}:
                print("No existe un proyecto con ese ID.")
                return
            self._mostrar_resumen_cierre(self.servicio_tiempo.resumen_proyecto(self.usuario, id_p))
        except PermisoDenegado as err:
            print(f"Permiso denegado: {err}")
        except ValueError as err:
            print(f"Error de validación: {err}")
        except Exception as err:
            print(f"Error en base de datos: {err}")

    @staticmethod
    def _mostrar_resumen_cierre(resumen) -> None:
        proyecto = resumen.proyecto
        print(f"\n=== RESUMEN DE HORAS: {proyecto.nombre_proyecto.upper()} ===")
        if proyecto.esta_cerrado and proyecto.fecha_cierre is not None:
            print(f"Estado: Cerrado el {proyecto.fecha_cierre.isoformat()}")
        else:
            print("Estado: Activo (resumen parcial)")
            print(f"Registros pendientes (no se cuentan): {resumen.pendientes_excluidos}")
        print("Horas aprobadas por empleado:")
        if resumen.horas_por_empleado:
            for _, nombre, horas in resumen.horas_por_empleado:
                print(f"  - {nombre}: {horas:.2f} h")
        else:
            print("  (sin horas aprobadas)")
        print(f"TOTAL GENERAL: {resumen.total_general:.2f} h")
        print(f"Registros rechazados (fuera del total): {resumen.rechazados_excluidos}")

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
                    if p.esta_cerrado:
                        print("El proyecto está cerrado: solo se puede consultar.")
                        continue
                    p.nombre_proyecto = self._leer_texto("Nuevo nombre: ")
                    p.descripcion = self._leer_texto("Nueva descripción: ", permitir_vacio=True)
                    p.fecha_de_inicio = self._leer_fecha_opcional("Nueva fecha inicio (YYYY-MM-DD, opcional): ")
                    ProyectoDAO.actualizar(p)
                    print("Proyecto actualizado.")
                elif op == "5":
                    id_p = self._leer_entero("ID proyecto a eliminar: ")
                    p = ProyectoDAO.buscar_por_id(id_p)
                    if p is not None and p.esta_cerrado:
                        print("El proyecto está cerrado: solo se puede consultar.")
                        continue
                    eliminados = ProyectoDAO.eliminar(id_p)
                    print("Proyecto eliminado." if eliminados else "No existía ese ID.")
                elif op == "0":
                    break
                else:
                    print("Opción no válida.")
            except ValueError as err:
                print(f"Error de validación: {err}")
            except Exception as err:
                print(f"Error en base de datos: {err}")