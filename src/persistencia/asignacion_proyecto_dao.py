from dominio.proyecto import Proyecto
from persistencia.conexion import abrir_conexion, obtener_motor
from persistencia.proyecto_dao import ProyectoDAO


class AsignacionProyectoDAO:
    @staticmethod
    def _marcador() -> str:
        return "?" if obtener_motor() == "sqlite" else "%s"

    @classmethod
    def asignar_empleado(cls, proyecto_id: int, empleado_id: int) -> bool:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql_existe = f"""
                SELECT 1 FROM asignacion_proyecto
                WHERE proyecto_id = {m} AND empleado_id = {m}
            """
            cursor.execute(sql_existe, (proyecto_id, empleado_id))
            if cursor.fetchone() is not None:
                return False

            sql_insert = f"""
                INSERT INTO asignacion_proyecto (proyecto_id, empleado_id)
                VALUES ({m}, {m})
            """
            cursor.execute(sql_insert, (proyecto_id, empleado_id))
            conexion.commit()
            return True
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def listar_proyectos_con_empleados(cls) -> list[dict]:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            sql = """
                SELECT
                    p.id,
                    p.nombre_proyecto,
                    p.estado_proyecto,
                    e.id,
                    e.nombre,
                    e.correo
                FROM asignacion_proyecto ap
                INNER JOIN proyecto p ON p.id = ap.proyecto_id
                INNER JOIN empleado e ON e.id = ap.empleado_id
                ORDER BY p.id, e.id
            """
            cursor.execute(sql)
            filas = cursor.fetchall()

            agrupado: dict[int, dict] = {}
            for p_id, p_nombre, p_estado, e_id, e_nombre, e_correo in filas:
                if p_id not in agrupado:
                    agrupado[p_id] = {
                        "proyecto_id": p_id,
                        "nombre_proyecto": p_nombre,
                        "estado_proyecto": p_estado,
                        "empleados": [],
                    }
                agrupado[p_id]["empleados"].append(
                    {
                        "id": e_id,
                        "nombre": e_nombre,
                        "correo": e_correo,
                    }
                )
            return list(agrupado.values())
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def quitar_empleado(cls, proyecto_id: int, empleado_id: int) -> int:
        """Quita al empleado del proyecto. Devuelve 0 si no estaba asignado."""
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            cursor.execute(
                f"DELETE FROM asignacion_proyecto WHERE proyecto_id = {m} AND empleado_id = {m}",
                (proyecto_id, empleado_id),
            )
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def proyectos_de_empleado(cls, empleado_id: int) -> list[Proyecto]:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            cursor.execute(
                f"""
                SELECT p.id, p.nombre_proyecto, p.descripcion, p.fecha_de_inicio,
                       p.estado_proyecto, p.fecha_cierre
                FROM proyecto p
                INNER JOIN asignacion_proyecto ap ON ap.proyecto_id = p.id
                WHERE ap.empleado_id = {m}
                ORDER BY p.id
                """,
                (empleado_id,),
            )
            return [ProyectoDAO._fila_a_proyecto(fila) for fila in cursor.fetchall()]
        finally:
            cursor.close()
            conexion.close()
