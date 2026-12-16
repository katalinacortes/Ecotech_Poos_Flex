from datetime import date


class Proyecto:
    MIN_NOMBRE = 2
    MAX_NOMBRE = 100

    # Estados posibles de un proyecto.
    ESTADO_ACTIVO = "activo"
    ESTADO_CERRADO = "cerrado"
    ESTADOS_VALIDOS = (ESTADO_ACTIVO, ESTADO_CERRADO)

    def __init__(
        self,
        nombre_proyecto: str,
        descripcion: str = "",
        fecha_de_inicio: date | None = None,
        id: int | None = None,
        estado: str = ESTADO_ACTIVO,
        fecha_cierre: date | None = None,
    ):
        self.id = id
        self.nombre_proyecto = nombre_proyecto
        self.descripcion = descripcion
        self.fecha_de_inicio = fecha_de_inicio
        self.estado = estado
        self.fecha_cierre = fecha_cierre

    @property
    def estado(self) -> str:
        return self._estado

    @estado.setter
    def estado(self, valor: str) -> None:
        limpio = (valor or self.ESTADO_ACTIVO).strip().lower()
        if limpio not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado de proyecto no válido: '{valor}'.")
        self._estado = limpio

    @property
    def esta_cerrado(self) -> bool:
        return self._estado == self.ESTADO_CERRADO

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

    def mostrar_informaciones(self) -> str:
        fecha_texto = (
            self.fecha_de_inicio.isoformat()
            if self.fecha_de_inicio is not None
            else "Sin fecha"
        )
        estado_texto = "Cerrado" if self.esta_cerrado else "Activo"
        if self.esta_cerrado and self.fecha_cierre is not None:
            estado_texto += f" ({self.fecha_cierre.isoformat()})"
        return (
            f"ID: {self.id} | Proyecto: {self.nombre_proyecto} | "
            f"Inicio: {fecha_texto} | Estado: {estado_texto} | Descripción: {self.descripcion}"
        )