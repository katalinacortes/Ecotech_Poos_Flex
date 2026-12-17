from datetime import date, datetime


class RegistroTiempo:
    MIN_HORAS = 0.5
    MAX_HORAS = 24.0
    MAX_DESCRIPCION = 200
    ESTADO_PENDIENTE = "pendiente"
    ESTADO_APROBADO = "aprobado"
    ESTADO_RECHAZADO = "rechazado"

    def __init__(
        self,
        fecha: date,
        horas_trabajadas: float,
        descripcion_de_tareas: str,
        empleado_id: int | None = None,
        proyecto_id: int | None = None,
        id: int | None = None,
        estado_revision: str = ESTADO_PENDIENTE,
        motivo_rechazo: str | None = None,
        revisado_por_id: int | None = None,
        fecha_revision: datetime | date | None = None,
    ):
        self.id = id
        self.empleado_id = empleado_id
        self.proyecto_id = proyecto_id
        self.fecha = fecha
        self.horas_trabajadas = horas_trabajadas
        self.descripcion_de_tareas = descripcion_de_tareas
        self.estado_revision = estado_revision
        self.motivo_rechazo = motivo_rechazo
        self.revisado_por_id = revisado_por_id
        self.fecha_revision = fecha_revision

    @classmethod
    def validar_horas_trabajadas(cls, horas: float) -> float:
        if isinstance(horas, bool) or not isinstance(horas, (int, float)):
            raise ValueError("Las horas trabajadas deben ser un número.")
        horas_float = float(horas)
        if not (cls.MIN_HORAS <= horas_float <= cls.MAX_HORAS):
            raise ValueError(
                f"Las horas trabajadas deben estar entre {cls.MIN_HORAS} y {cls.MAX_HORAS}."
            )
        return horas_float

    @classmethod
    def validar_estado_revision(cls, estado: str) -> str:
        if not isinstance(estado, str):
            raise ValueError("El estado de revisión debe ser texto.")
        estado_limpio = estado.strip().lower()
        if estado_limpio not in (
            cls.ESTADO_PENDIENTE,
            cls.ESTADO_APROBADO,
            cls.ESTADO_RECHAZADO,
        ):
            raise ValueError(
                f"El estado de revisión debe ser '{cls.ESTADO_PENDIENTE}', "
                f"'{cls.ESTADO_APROBADO}' o '{cls.ESTADO_RECHAZADO}'."
            )
        return estado_limpio

    @property
    def fecha(self) -> date:
        return self._fecha

    @fecha.setter
    def fecha(self, valor: date) -> None:
        if not isinstance(valor, date):
            raise ValueError("La fecha del registro debe ser un objeto date válido.")
        self._fecha = valor

    @property
    def horas_trabajadas(self) -> float:
        return self._horas_trabajadas

    @horas_trabajadas.setter
    def horas_trabajadas(self, valor: float) -> None:
        self._horas_trabajadas = self.validar_horas_trabajadas(valor)

    @property
    def descripcion_de_tareas(self) -> str:
        return self._descripcion_de_tareas

    @descripcion_de_tareas.setter
    def descripcion_de_tareas(self, valor: str) -> None:
        if not isinstance(valor, str):
            raise ValueError("La descripción de tareas debe ser texto.")
        texto_limpio = valor.strip()
        if not texto_limpio:
            raise ValueError("La descripción de tareas no puede estar vacía.")
        if len(texto_limpio) > self.MAX_DESCRIPCION:
            raise ValueError(
                f"La descripción de tareas no puede superar los {self.MAX_DESCRIPCION} caracteres."
            )
        self._descripcion_de_tareas = texto_limpio

    @property
    def estado_revision(self) -> str:
        return self._estado_revision

    @estado_revision.setter
    def estado_revision(self, valor: str) -> None:
        self._estado_revision = self.validar_estado_revision(valor)

    @property
    def motivo_rechazo(self) -> str | None:
        return self._motivo_rechazo

    @motivo_rechazo.setter
    def motivo_rechazo(self, valor: str | None) -> None:
        if valor is None:
            self._motivo_rechazo = None
            return
        if not isinstance(valor, str):
            raise ValueError("El motivo de rechazo debe ser texto o None.")
        motivo_limpio = valor.strip()
        if not motivo_limpio:
            raise ValueError("El motivo de rechazo no puede estar vacío.")
        self._motivo_rechazo = motivo_limpio

    @property
    def revisado_por_id(self) -> int | None:
        return self._revisado_por_id

    @revisado_por_id.setter
    def revisado_por_id(self, valor: int | None) -> None:
        if valor is not None and (isinstance(valor, bool) or not isinstance(valor, int)):
            raise ValueError("El ID del revisor debe ser un entero o None.")
        self._revisado_por_id = valor

    @property
    def fecha_revision(self) -> datetime | date | None:
        return self._fecha_revision

    @fecha_revision.setter
    def fecha_revision(self, valor: datetime | date | None) -> None:
        if valor is not None and not isinstance(valor, (datetime, date)):
            raise ValueError("La fecha de revisión debe ser una fecha válida o None.")
        self._fecha_revision = valor

    def esta_pendiente(self) -> bool:
        return self._estado_revision == self.ESTADO_PENDIENTE

    def esta_aprobado(self) -> bool:
        return self._estado_revision == self.ESTADO_APROBADO

    def esta_rechazado(self) -> bool:
        return self._estado_revision == self.ESTADO_RECHAZADO

    def aprobar(
        self,
        revisado_por_id: int,
        fecha_revision: datetime | date | None = None,
    ) -> None:
        if self.esta_aprobado():
            raise ValueError("El registro ya se encuentra aprobado y no puede modificarse.")
        if not self.esta_pendiente():
            raise ValueError("Solo se pueden aprobar registros en estado pendiente.")
        self._estado_revision = self.ESTADO_APROBADO
        self._motivo_rechazo = None
        self.revisado_por_id = revisado_por_id
        self.fecha_revision = (
            fecha_revision if fecha_revision is not None else datetime.now()
        )

    def rechazar(
        self,
        motivo: str,
        revisado_por_id: int,
        fecha_revision: datetime | date | None = None,
    ) -> None:
        if self.esta_aprobado():
            raise ValueError("El registro ya se encuentra aprobado y no puede rechazarse.")
        if not self.esta_pendiente():
            raise ValueError("Solo se pueden rechazar registros en estado pendiente.")
        self.motivo_rechazo = motivo
        self._estado_revision = self.ESTADO_RECHAZADO
        self.revisado_por_id = revisado_por_id
        self.fecha_revision = (
            fecha_revision if fecha_revision is not None else datetime.now()
        )

    def corregir_y_reenviar(
        self,
        horas_trabajadas: float | None = None,
        fecha: date | None = None,
        descripcion_de_tareas: str | None = None,
    ) -> None:
        if self.esta_aprobado():
            raise ValueError("No se puede modificar ni reenviar un registro aprobado.")
        if not self.esta_rechazado():
            raise ValueError("Solo se pueden corregir y reenviar registros rechazados.")
        if horas_trabajadas is not None:
            self.horas_trabajadas = horas_trabajadas
        if fecha is not None:
            self.fecha = fecha
        if descripcion_de_tareas is not None:
            self.descripcion_de_tareas = descripcion_de_tareas
        self._estado_revision = self.ESTADO_PENDIENTE
        self._motivo_rechazo = None

    def mostrar_resumen(self) -> str:
        return (
            f"ID: {self.id} | Fecha: {self.fecha.isoformat()} | "
            f"Horas: {self.horas_trabajadas} | Tareas: {self.descripcion_de_tareas}"
        )