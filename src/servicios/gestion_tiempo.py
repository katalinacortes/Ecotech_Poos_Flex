"""Reglas de negocio del registro de tiempo y del cierre de proyectos.

Toda operación recibe el usuario que tiene la sesión iniciada y comprueba sus
permisos ANTES de tocar la base de datos. Así las reglas se cumplen aunque
alguien llame a estas funciones desde otro menú o desde otro script.
"""

from datetime import date

from dominio.proyecto import Proyecto
from dominio.registro_tiempo import RegistroTiempo
from persistencia.asignacion_dao import AsignacionProyectoDAO
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.proyecto_dao import ProyectoDAO
from persistencia.registro_tiempo_dao import RegistroTiempoDAO
from servicios.autenticacion import es_administrador_autorizado


class PermisoDenegado(Exception):
    """El usuario no tiene permiso para realizar la operación."""


class ResumenCierre:
    """Resultado de cerrar un proyecto: horas aprobadas por empleado y total general."""

    def __init__(self, proyecto: Proyecto, horas_por_empleado: list[tuple[int, str, float]],
                 pendientes_excluidos: int, rechazados_excluidos: int) -> None:
        self.proyecto = proyecto
        self.horas_por_empleado = horas_por_empleado
        self.total_general = sum(horas for _, _, horas in horas_por_empleado)
        self.pendientes_excluidos = pendientes_excluidos
        self.rechazados_excluidos = rechazados_excluidos


class ServicioGestionTiempo:
    # ==================== PERMISOS ====================
    @staticmethod
    def _exigir_sesion(usuario) -> None:
        if usuario is None or getattr(usuario, "empleado_id", None) is None:
            raise PermisoDenegado("Debes iniciar sesión para realizar esta operación.")

    @classmethod
    def es_admin(cls, usuario) -> bool:
        # Doble control: el rol guardado debe ser admin Y el correo debe estar
        # en la lista ADMIN_USUARIOS del .env.
        try:
            return (
                usuario is not None
                and getattr(usuario, "rol", "") == "admin"
                and es_administrador_autorizado(usuario.nombre_usuario)
            )
        except ValueError:
            # ADMIN_USUARIOS mal configurado: por seguridad nadie es admin.
            return False

    @classmethod
    def _exigir_admin(cls, usuario, accion: str) -> None:
        cls._exigir_sesion(usuario)
        if not cls.es_admin(usuario):
            raise PermisoDenegado(f"Solo un administrador puede {accion}.")

    @staticmethod
    def _obtener_proyecto_activo(proyecto_id: int) -> Proyecto:
        proyecto = ProyectoDAO.buscar_por_id(proyecto_id)
        if proyecto is None:
            raise ValueError("El proyecto no existe.")
        if proyecto.esta_cerrado:
            raise ValueError(
                f"El proyecto '{proyecto.nombre_proyecto}' está cerrado; ya no admite cambios."
            )
        return proyecto

    # ==================== REGISTRAR TIEMPO ====================
    def registrar_tiempo(self, usuario, proyecto_id: int, fecha: date,
                         horas: float, descripcion: str) -> RegistroTiempo:
        """Guarda un registro de tiempo del propio usuario. Queda en estado pendiente."""
        # 1. Permisos: sesión válida y ficha de empleado existente.
        self._exigir_sesion(usuario)
        if EmpleadoDAO.buscar_por_id(usuario.empleado_id) is None:
            raise PermisoDenegado("Tu cuenta no tiene una ficha de empleado asociada.")

        # 2. Estado del proyecto: debe existir y estar activo.
        proyecto = self._obtener_proyecto_activo(proyecto_id)

        # 3. Permiso sobre el proyecto: el empleado debe estar asignado.
        if not AsignacionProyectoDAO.esta_asignado(usuario.empleado_id, proyecto.id):
            raise PermisoDenegado(
                f"No estás asignado/a al proyecto '{proyecto.nombre_proyecto}'."
            )

        # 4. No se puede registrar tiempo en el futuro.
        if fecha > date.today():
            raise ValueError("No puedes registrar horas en una fecha futura.")

        # 5. Validaciones del propio registro (horas, descripción) las hace el dominio.
        registro = RegistroTiempo(
            fecha=fecha,
            horas_trabajadas=horas,
            descripcion_de_tareas=descripcion,
            empleado_id=usuario.empleado_id,
            proyecto_id=proyecto.id,
            estado=RegistroTiempo.ESTADO_PENDIENTE,
        )
        return RegistroTiempoDAO.insertar(registro)

    def mis_registros(self, usuario) -> list[RegistroTiempo]:
        """Consulta: el empleado ve sus registros con estado, motivo y última decisión."""
        self._exigir_sesion(usuario)
        return RegistroTiempoDAO.listar_por_empleado(usuario.empleado_id)

    # ==================== CORREGIR RECHAZADOS (empleado) ====================
    def mis_rechazados_corregibles(self, usuario) -> list[RegistroTiempo]:
        """Rechazados del propio empleado que aún pueden corregirse (proyecto activo)."""
        self._exigir_sesion(usuario)
        activos = {p.id for p in ProyectoDAO.listar() if not p.esta_cerrado}
        return [
            r for r in RegistroTiempoDAO.listar_por_empleado(usuario.empleado_id)
            if r.estado == RegistroTiempo.ESTADO_RECHAZADO and r.proyecto_id in activos
        ]

    def corregir_rechazado(self, usuario, id_registro: int, fecha: date,
                           horas: float, descripcion: str) -> RegistroTiempo:
        """El empleado corrige un registro rechazado y lo reenvía (vuelve a pendiente)."""
        self._exigir_sesion(usuario)
        registro = RegistroTiempoDAO.buscar_por_id(id_registro)
        if registro is None:
            raise ValueError("No existe un registro con ese ID.")
        # Solo el dueño del registro puede corregirlo.
        if registro.empleado_id != usuario.empleado_id:
            raise PermisoDenegado("Solo puedes corregir tus propios registros.")
        # Los aprobados quedan bloqueados para el empleado.
        if registro.estado == RegistroTiempo.ESTADO_APROBADO:
            raise PermisoDenegado("Los registros aprobados no se pueden modificar.")
        if registro.estado == RegistroTiempo.ESTADO_PENDIENTE:
            raise ValueError("Este registro ya está pendiente de revisión; no necesita corrección.")
        # Proyecto cerrado: los rechazados quedan como están, sin corrección posible.
        self._obtener_proyecto_activo(registro.proyecto_id)
        if fecha > date.today():
            raise ValueError("No puedes registrar horas en una fecha futura.")

        # Las validaciones de horas y descripción las hace el dominio al asignar.
        registro.fecha = fecha
        registro.horas_trabajadas = horas
        registro.descripcion_de_tareas = descripcion
        if not RegistroTiempoDAO.corregir_rechazado(registro):
            raise ValueError("El registro ya no está rechazado; no se guardaron cambios.")
        registro.estado = RegistroTiempo.ESTADO_PENDIENTE
        return registro

    # ==================== APROBAR / RECHAZAR (solo admin) ====================
    def registros_pendientes(self, usuario) -> list[RegistroTiempo]:
        """Pendientes de proyectos activos (los únicos que se pueden revisar)."""
        self._exigir_admin(usuario, "revisar registros de tiempo")
        activos = {p.id for p in ProyectoDAO.listar() if not p.esta_cerrado}
        return [
            r for r in RegistroTiempoDAO.listar_por_estado(RegistroTiempo.ESTADO_PENDIENTE)
            if r.proyecto_id in activos
        ]

    def registros_rechazados(self, usuario) -> list[RegistroTiempo]:
        self._exigir_admin(usuario, "consultar los registros rechazados")
        return RegistroTiempoDAO.listar_por_estado(RegistroTiempo.ESTADO_RECHAZADO)

    def _registro_pendiente_revisable(self, id_registro: int) -> RegistroTiempo:
        registro = RegistroTiempoDAO.buscar_por_id(id_registro)
        if registro is None:
            raise ValueError("No existe un registro con ese ID.")
        if registro.estado != RegistroTiempo.ESTADO_PENDIENTE:
            raise ValueError(f"El registro ya fue revisado (estado: {registro.estado}).")
        # Un proyecto cerrado no admite revisiones.
        self._obtener_proyecto_activo(registro.proyecto_id)
        return registro

    def aprobar(self, usuario, id_registro: int) -> None:
        self._exigir_admin(usuario, "aprobar registros de tiempo")
        self._registro_pendiente_revisable(id_registro)
        if not RegistroTiempoDAO.cambiar_estado(
            id_registro, RegistroTiempo.ESTADO_APROBADO, usuario.nombre_usuario
        ):
            raise ValueError("El registro ya no está pendiente.")

    def rechazar(self, usuario, id_registro: int, motivo: str) -> None:
        self._exigir_admin(usuario, "rechazar registros de tiempo")
        motivo_limpio = RegistroTiempo.validar_motivo_rechazo(motivo)
        self._registro_pendiente_revisable(id_registro)
        if not RegistroTiempoDAO.cambiar_estado(
            id_registro, RegistroTiempo.ESTADO_RECHAZADO, usuario.nombre_usuario, motivo_limpio
        ):
            raise ValueError("El registro ya no está pendiente.")

    # ==================== PROYECTOS CERRADOS: SOLO CONSULTA ====================
    def exigir_proyecto_modificable(self, usuario, proyecto_id: int) -> Proyecto:
        """Para cambios del admin sobre un proyecto (editar, eliminar, asignar, quitar)."""
        self._exigir_admin(usuario, "modificar proyectos")
        return self._obtener_proyecto_activo(proyecto_id)

    # ==================== CIERRE DE PROYECTO (solo admin) ====================
    def pendientes_del_proyecto(self, usuario, proyecto_id: int) -> int:
        self._exigir_admin(usuario, "cerrar proyectos")
        return RegistroTiempoDAO.contar_por_estado_en_proyecto(
            proyecto_id, RegistroTiempo.ESTADO_PENDIENTE
        )

    @staticmethod
    def _armar_resumen(proyecto: Proyecto) -> ResumenCierre:
        # Solo se suman los registros aprobados; los rechazados quedan fuera del total.
        return ResumenCierre(
            proyecto=proyecto,
            horas_por_empleado=RegistroTiempoDAO.resumen_horas_aprobadas(proyecto.id),
            pendientes_excluidos=RegistroTiempoDAO.contar_por_estado_en_proyecto(
                proyecto.id, RegistroTiempo.ESTADO_PENDIENTE
            ),
            rechazados_excluidos=RegistroTiempoDAO.contar_por_estado_en_proyecto(
                proyecto.id, RegistroTiempo.ESTADO_RECHAZADO
            ),
        )

    def cerrar_proyecto(self, usuario, proyecto_id: int) -> ResumenCierre:
        self._exigir_admin(usuario, "cerrar proyectos")
        proyecto = self._obtener_proyecto_activo(proyecto_id)

        pendientes = RegistroTiempoDAO.contar_por_estado_en_proyecto(
            proyecto.id, RegistroTiempo.ESTADO_PENDIENTE
        )
        if pendientes:
            raise ValueError(
                f"No se puede cerrar '{proyecto.nombre_proyecto}': tiene {pendientes} "
                "registro(s) pendiente(s). Apruébalos o recházalos primero."
            )

        # El UPDATE vuelve a comprobar en la BD que siga activo y sin pendientes.
        if not ProyectoDAO.cerrar(proyecto.id, date.today()):
            raise ValueError(
                "No se pudo cerrar: el proyecto ya está cerrado o recibió registros pendientes."
            )
        proyecto.estado = Proyecto.ESTADO_CERRADO
        proyecto.fecha_cierre = date.today()
        return self._armar_resumen(proyecto)

    def resumen_proyecto(self, usuario, proyecto_id: int) -> ResumenCierre:
        """Consulta del resumen de horas aprobadas (sirve también para proyectos cerrados)."""
        self._exigir_admin(usuario, "consultar el resumen de un proyecto")
        proyecto = ProyectoDAO.buscar_por_id(proyecto_id)
        if proyecto is None:
            raise ValueError("El proyecto no existe.")
        return self._armar_resumen(proyecto)
