from dominio.empleado import Empleado
from dominio.proyecto import Proyecto
from persistencia.conexion import abrir_conexion, marcador_parametro
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.proyecto_dao import ProyectoDAO


class AsignacionProyectoDAO:
    """Maneja la tabla empleado_proyecto (qué empleados trabajan en qué proyectos)."""

    @staticmethod
    def esta_asignado(empleado_id: int, proyecto_id: int) -> bool:
        m = marcador_parametro()
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute(
                f"SELECT 1 FROM empleado_proyecto WHERE empleado_id = {m} AND proyecto_id = {m}",
                (empleado_id, proyecto_id),
            )
            return cursor.fetchone() is not None
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def asignar(cls, empleado_id: int, proyecto_id: int) -> bool:
        """Asigna el proyecto al empleado. Devuelve False si ya estaba asignado."""
        if cls.esta_asignado(empleado_id, proyecto_id):
            return False
        m = marcador_parametro()
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute(
                f"INSERT INTO empleado_proyecto (empleado_id, proyecto_id) VALUES ({m}, {m})",
                (empleado_id, proyecto_id),
            )
            conexion.commit()
            return True
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def quitar(empleado_id: int, proyecto_id: int) -> int:
        m = marcador_parametro()
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute(
                f"DELETE FROM empleado_proyecto WHERE empleado_id = {m} AND proyecto_id = {m}",
                (empleado_id, proyecto_id),
            )
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def proyectos_de_empleado(empleado_id: int) -> list[Proyecto]:
        m = marcador_parametro()
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute(
                f"""
                SELECT p.id, p.nombre_proyecto, p.descripcion, p.fecha_de_inicio, p.estado, p.fecha_cierre
                FROM proyecto p
                JOIN empleado_proyecto ep ON ep.proyecto_id = p.id
                WHERE ep.empleado_id = {m}
                ORDER BY p.id
                """,
                (empleado_id,),
            )
            return [ProyectoDAO._fila_a_proyecto(fila) for fila in cursor.fetchall()]
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def empleados_de_proyecto(proyecto_id: int) -> list[Empleado]:
        m = marcador_parametro()
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute(
                f"""
                SELECT e.id, e.nombre, e.correo, e.salario, e.fecha_inicio_contrato, e.departamento_id
                FROM empleado e
                JOIN empleado_proyecto ep ON ep.empleado_id = e.id
                WHERE ep.proyecto_id = {m}
                ORDER BY e.id
                """,
                (proyecto_id,),
            )
            return [EmpleadoDAO._fila_a_empleado(fila) for fila in cursor.fetchall()]
        finally:
            cursor.close()
            conexion.close()
