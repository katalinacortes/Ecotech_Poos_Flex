from datetime import date, datetime
from dominio.registro_tiempo import RegistroTiempo
from persistencia.conexion import abrir_conexion, obtener_motor


# Columnas que se leen siempre, en este orden (ver _fila_a_registro).
_COLUMNAS = """
    id, fecha, horas_trabajadas, descripcion_de_tareas,
    empleado_id, proyecto_id, estado, motivo_rechazo,
    revisado_por, fecha_revision, ultima_decision
"""


class RegistroTiempoDAO:
    @staticmethod
    def _marcador() -> str:
        return "?" if obtener_motor() == "sqlite" else "%s"

    @staticmethod
    def _convertir_fecha(valor) -> date | None:
        if valor is None:
            return None
        if isinstance(valor, datetime):
            return valor.date()
        if isinstance(valor, date):
            return valor
        return date.fromisoformat(str(valor))

    @classmethod
    def _fila_a_registro(cls, fila: tuple) -> RegistroTiempo:
        (
            id_registro,
            fecha_valor,
            horas_trabajadas,
            descripcion_de_tareas,
            empleado_id,
            proyecto_id,
            estado,
            motivo_rechazo,
            revisado_por,
            fecha_revision,
            ultima_decision,
        ) = fila
        return RegistroTiempo(
            fecha=cls._convertir_fecha(fecha_valor),
            horas_trabajadas=float(horas_trabajadas),
            descripcion_de_tareas=descripcion_de_tareas,
            empleado_id=empleado_id,
            proyecto_id=proyecto_id,
            id=id_registro,
            estado=estado or RegistroTiempo.ESTADO_PENDIENTE,
            motivo_rechazo=motivo_rechazo,
            revisado_por=revisado_por,
            fecha_revision=cls._convertir_fecha(fecha_revision),
            ultima_decision=ultima_decision,
        )

    @classmethod
    def _consultar(cls, where: str = "", parametros: tuple = ()) -> list[RegistroTiempo]:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            sql = f"SELECT {_COLUMNAS} FROM registro_tiempo {where} ORDER BY fecha DESC, id DESC"
            cursor.execute(sql, parametros)
            return [cls._fila_a_registro(fila) for fila in cursor.fetchall()]
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def insertar(cls, registro: RegistroTiempo) -> RegistroTiempo:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql = f"""
                INSERT INTO registro_tiempo (
                    fecha, horas_trabajadas, descripcion_de_tareas,
                    empleado_id, proyecto_id, estado
                )
                VALUES ({m}, {m}, {m}, {m}, {m}, {m})
            """
            cursor.execute(
                sql,
                (
                    registro.fecha.isoformat(),
                    registro.horas_trabajadas,
                    registro.descripcion_de_tareas,
                    registro.empleado_id,
                    registro.proyecto_id,
                    registro.estado,
                ),
            )
            registro.id = cursor.lastrowid
            conexion.commit()
            return registro
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def listar(cls) -> list[RegistroTiempo]:
        return cls._consultar()

    @classmethod
    def listar_por_estado(cls, estado: str) -> list[RegistroTiempo]:
        m = cls._marcador()
        return cls._consultar(f"WHERE estado = {m}", (estado,))

    @classmethod
    def listar_por_empleado(cls, empleado_id: int) -> list[RegistroTiempo]:
        m = cls._marcador()
        return cls._consultar(f"WHERE empleado_id = {m}", (empleado_id,))

    @classmethod
    def contar_por_estado_en_proyecto(cls, proyecto_id: int, estado: str) -> int:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            cursor.execute(
                f"SELECT COUNT(*) FROM registro_tiempo WHERE proyecto_id = {m} AND estado = {m}",
                (proyecto_id, estado),
            )
            return int(cursor.fetchone()[0])
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def buscar_por_id(cls, id_registro: int) -> RegistroTiempo | None:
        m = cls._marcador()
        registros = cls._consultar(f"WHERE id = {m}", (id_registro,))
        return registros[0] if registros else None

    @classmethod
    def cambiar_estado(
        cls,
        id_registro: int,
        nuevo_estado: str,
        revisado_por: str,
        motivo_rechazo: str | None = None,
    ) -> int:
        """Aprueba o rechaza un registro. Solo modifica registros que siguen pendientes.

        Devuelve 1 si se actualizó, 0 si no existía o ya había sido revisado.
        """
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql = f"""
                UPDATE registro_tiempo
                SET estado = {m}, ultima_decision = {m}, motivo_rechazo = {m},
                    revisado_por = {m}, fecha_revision = {m}
                WHERE id = {m} AND estado = {m}
            """
            cursor.execute(
                sql,
                (
                    nuevo_estado,
                    nuevo_estado,
                    motivo_rechazo,
                    revisado_por,
                    date.today().isoformat(),
                    id_registro,
                    RegistroTiempo.ESTADO_PENDIENTE,
                ),
            )
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def corregir_rechazado(cls, registro: RegistroTiempo) -> int:
        """Guarda la corrección de un registro rechazado y lo devuelve a pendiente.

        Solo afecta si el registro sigue rechazado y pertenece al mismo empleado.
        La última decisión (motivo, responsable y fecha) se conserva.
        """
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql = f"""
                UPDATE registro_tiempo
                SET fecha = {m}, horas_trabajadas = {m}, descripcion_de_tareas = {m},
                    estado = {m}
                WHERE id = {m} AND empleado_id = {m} AND estado = {m}
            """
            cursor.execute(
                sql,
                (
                    registro.fecha.isoformat(),
                    registro.horas_trabajadas,
                    registro.descripcion_de_tareas,
                    RegistroTiempo.ESTADO_PENDIENTE,
                    registro.id,
                    registro.empleado_id,
                    RegistroTiempo.ESTADO_RECHAZADO,
                ),
            )
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def resumen_horas_aprobadas(cls, proyecto_id: int) -> list[tuple[int, str, float]]:
        """Suma las horas APROBADAS del proyecto agrupadas por empleado.

        Los registros pendientes y rechazados quedan fuera por el filtro de estado.
        Devuelve una lista de (empleado_id, nombre_empleado, total_horas).
        """
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql = f"""
                SELECT e.id, e.nombre, SUM(r.horas_trabajadas)
                FROM registro_tiempo r
                JOIN empleado e ON e.id = r.empleado_id
                WHERE r.proyecto_id = {m} AND r.estado = {m}
                GROUP BY e.id, e.nombre
                ORDER BY e.nombre
            """
            cursor.execute(sql, (proyecto_id, RegistroTiempo.ESTADO_APROBADO))
            return [(fila[0], fila[1], float(fila[2])) for fila in cursor.fetchall()]
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def actualizar(cls, registro: RegistroTiempo) -> int:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql = f"""
                UPDATE registro_tiempo
                SET fecha = {m}, horas_trabajadas = {m},
                    descripcion_de_tareas = {m}, empleado_id = {m},
                    proyecto_id = {m}
                WHERE id = {m}
            """
            cursor.execute(
                sql,
                (
                    registro.fecha.isoformat(),
                    registro.horas_trabajadas,
                    registro.descripcion_de_tareas,
                    registro.empleado_id,
                    registro.proyecto_id,
                    registro.id,
                ),
            )
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()

    @classmethod
    def eliminar(cls, id_registro: int) -> int:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        try:
            m = cls._marcador()
            sql = f"DELETE FROM registro_tiempo WHERE id = {m}"
            cursor.execute(sql, (id_registro,))
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()
