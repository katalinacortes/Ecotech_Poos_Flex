from datetime import date


class RegistroTiempo:
    MIN_HORAS = 0.5
    MAX_HORAS = 24.0
    MAX_DESCRIPCION = 200
    MIN_MOTIVO = 5
    MAX_MOTIVO = 200

    # Estados del registro: todo registro nuevo queda pendiente hasta que un
    # administrador lo apruebe o lo rechace.
    ESTADO_PENDIENTE = "pendiente"
    ESTADO_APROBADO = "aprobado"
    ESTADO_RECHAZADO = "rechazado"
    ESTADOS_VALIDOS = (ESTADO_PENDIENTE, ESTADO_APROBADO, ESTADO_RECHAZADO)

    def __init__(
        self,
        fecha: date,
        horas_trabajadas: float,
        descripcion_de_tareas: str,
        empleado_id: int | None = None,
        proyecto_id: int | None = None,
        id: int | None = None,
        estado: str = ESTADO_PENDIENTE,
        motivo_rechazo: str | None = None,
        revisado_por: str | None = None,
        fecha_revision: date | None = None,
        ultima_decision: str | None = None,
    ):
        self.id = id
        self.empleado_id = empleado_id
        self.proyecto_id = proyecto_id
        self.fecha = fecha
        self.horas_trabajadas = horas_trabajadas
        self.descripcion_de_tareas = descripcion_de_tareas
        self.estado = estado
        self.motivo_rechazo = motivo_rechazo
        self.revisado_por = revisado_por
        self.fecha_revision = fecha_revision
        # Última decisión del administrador (aprobado/rechazado). Se conserva aunque
        # el empleado corrija un rechazo y el registro vuelva a quedar pendiente.
        self.ultima_decision = ultima_decision

    @property
    def estado(self) -> str:
        return self._estado

    @estado.setter
    def estado(self, valor: str) -> None:
        limpio = (valor or self.ESTADO_PENDIENTE).strip().lower()
        if limpio not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado de registro no válido: '{valor}'.")
        self._estado = limpio

    @classmethod
    def validar_motivo_rechazo(cls, motivo: str) -> str:
        """El motivo es obligatorio al rechazar: no puede estar vacío ni ser demasiado corto."""
        texto = (motivo or "").strip()
        if len(texto) < cls.MIN_MOTIVO:
            raise ValueError(
                f"El motivo del rechazo es obligatorio (mínimo {cls.MIN_MOTIVO} caracteres)."
            )
        if len(texto) > cls.MAX_MOTIVO:
            raise ValueError(f"El motivo no puede superar los {cls.MAX_MOTIVO} caracteres.")
        return texto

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

    def mostrar_resumen(self) -> str:
        texto = (
            f"ID: {self.id} | Fecha: {self.fecha.isoformat()} | "
            f"Horas: {self.horas_trabajadas} | Estado: {self.estado.capitalize()} | "
            f"Tareas: {self.descripcion_de_tareas}"
        )
        if self.estado == self.ESTADO_RECHAZADO and self.motivo_rechazo:
            texto += f" | Motivo rechazo: {self.motivo_rechazo}"
        elif self.estado == self.ESTADO_PENDIENTE and self.ultima_decision == self.ESTADO_RECHAZADO:
            texto += f" | Corregido y reenviado (motivo del rechazo anterior: {self.motivo_rechazo})"
        if self.ultima_decision:
            fecha_rev = self.fecha_revision.isoformat() if self.fecha_revision else "-"
            texto += (
                f" | Última decisión: {self.ultima_decision} por {self.revisado_por} el {fecha_rev}"
            )
        return texto