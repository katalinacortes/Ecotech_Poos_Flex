from datetime import date


class Proyecto:
    MIN_NOMBRE = 2
    MAX_NOMBRE = 100
    ESTADO_ACTIVO = "activo"
    ESTADO_CERRADO = "cerrado"

    def __init__(
        self,
        nombre_proyecto: str,
        descripcion: str = "",
        fecha_de_inicio: date | None = None,
        id: int | None = None,
        estado_proyecto: str = ESTADO_ACTIVO,
        fecha_cierre: date | None = None,
    ):
        self.id = id
        self.nombre_proyecto = nombre_proyecto
        self.descripcion = descripcion
        self.fecha_de_inicio = fecha_de_inicio
        self.estado_proyecto = estado_proyecto
        self.fecha_cierre = fecha_cierre

    @staticmethod
    def validar_nombre_proyecto(nombre: str) -> str:
        if not isinstance(nombre, str):
            raise ValueError("El nombre del proyecto debe ser texto.")
        nombre_limpio = nombre.strip()
        if not (Proyecto.MIN_NOMBRE <= len(nombre_limpio) <= Proyecto.MAX_NOMBRE):
            raise ValueError(
                f"El nombre del proyecto debe tener entre {Proyecto.MIN_NOMBRE} y {Proyecto.MAX_NOMBRE} caracteres."
            )
        return nombre_limpio

    @classmethod
    def validar_estado_proyecto(cls, estado: str) -> str:
        if not isinstance(estado, str):
            raise ValueError("El estado del proyecto debe ser texto.")
        estado_limpio = estado.strip().lower()
        if estado_limpio not in (cls.ESTADO_ACTIVO, cls.ESTADO_CERRADO):
            raise ValueError(
                f"El estado del proyecto debe ser '{cls.ESTADO_ACTIVO}' o '{cls.ESTADO_CERRADO}'."
            )
        return estado_limpio

    @property
    def nombre_proyecto(self) -> str:
        return self._nombre_proyecto

    @nombre_proyecto.setter
    def nombre_proyecto(self, valor: str) -> None:
        self._nombre_proyecto = self.validar_nombre_proyecto(valor)

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        if not isinstance(valor, str):
            raise ValueError("La descripción debe ser texto.")
        self._descripcion = valor.strip()

    @property
    def fecha_de_inicio(self) -> date | None:
        return self._fecha_de_inicio

    @fecha_de_inicio.setter
    def fecha_de_inicio(self, valor: date | None) -> None:
        if valor is not None and not isinstance(valor, date):
            raise ValueError("La fecha de inicio debe ser una fecha válida o None.")
        self._fecha_de_inicio = valor

    @property
    def estado_proyecto(self) -> str:
        return self._estado_proyecto

    @estado_proyecto.setter
    def estado_proyecto(self, valor: str) -> None:
        self._estado_proyecto = self.validar_estado_proyecto(valor)

    @property
    def fecha_cierre(self) -> date | None:
        return self._fecha_cierre

    @fecha_cierre.setter
    def fecha_cierre(self, valor: date | None) -> None:
        if valor is not None and not isinstance(valor, date):
            raise ValueError("La fecha de cierre debe ser una fecha válida o None.")
        self._fecha_cierre = valor

    def esta_activo(self) -> bool:
        return self._estado_proyecto == self.ESTADO_ACTIVO

    def esta_cerrado(self) -> bool:
        return self._estado_proyecto == self.ESTADO_CERRADO

    def validar_permite_operacion_escritura(self) -> None:
        if self.esta_cerrado():
            raise ValueError("El proyecto está cerrado: solo se permiten consultas.")

    def cerrar(self, fecha_cierre: date | None = None) -> None:
        if self.esta_cerrado():
            raise ValueError("El proyecto ya se encuentra cerrado.")
        if fecha_cierre is not None and not isinstance(fecha_cierre, date):
            raise ValueError("La fecha de cierre debe ser una fecha válida o None.")
        self._estado_proyecto = self.ESTADO_CERRADO
        self._fecha_cierre = fecha_cierre if fecha_cierre is not None else date.today()

    def mostrar_informaciones(self) -> str:
        fecha_texto = (
            self.fecha_de_inicio.isoformat()
            if self.fecha_de_inicio is not None
            else "Sin fecha"
        )
        return (
            f"ID: {self.id} | Proyecto: {self.nombre_proyecto} | "
            f"Inicio: {fecha_texto} | Descripción: {self.descripcion}"
        )