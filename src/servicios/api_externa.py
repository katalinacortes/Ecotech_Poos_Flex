import re
import requests

TIMEOUT_SEGUNDOS = 8
URL_INDICADORES = "https://mindicador.cl/api"
# Ejemplo para clima con Open-Meteo (sin requerir clave) o tu endpoint configurado
URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
URL_CLIMA = "https://api.open-meteo.com/v1/forecast"


def _validar_texto_consulta(valor: str, campo: str) -> str:
    limpio = " ".join(valor.strip().split())
    if not limpio:
        raise ValueError(f"El campo '{campo}' no puede estar vacío.")
    if len(limpio) > 50 or not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9 _-]+", limpio):
        raise ValueError(f"El valor de '{campo}' contiene caracteres no permitidos.")
    return limpio


def obtener_indicador_economico(codigo_moneda: str = "dolar") -> dict:
    codigo = _validar_texto_consulta(codigo_moneda, "moneda").lower()
    try:
        resp = requests.get(
            f"{URL_INDICADORES}/{codigo}",
            timeout=TIMEOUT_SEGUNDOS,
            headers={"User-Agent": "EcoTechApp/1.0"},
        )
        if resp.status_code == 404:
            raise ValueError("No se encontró el indicador económico solicitado.")
        if resp.status_code >= 500:
            raise RuntimeError("El servicio de indicadores económicos no está disponible en este momento.")
        if resp.status_code != 200:
            raise RuntimeError(f"Respuesta inesperada del servicio (código HTTP {resp.status_code}).")

        datos = resp.json()
        serie = datos.get("serie") or []
        if not serie:
            raise RuntimeError("La respuesta de la API no contiene datos válidos.")

        ultimo = serie[0]
        return {
            "codigo": codigo,
            "nombre": datos.get("nombre", codigo),
            "valor": ultimo.get("valor"),
            "fecha": ultimo.get("fecha", "")[:10],
        }
    except requests.exceptions.Timeout:
        raise RuntimeError("Tiempo de espera agotado al consultar el servicio económico.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Error de conexión de red al consultar el servicio económico.")
    except ValueError:
        raise
    except requests.exceptions.RequestException:
        raise RuntimeError("Error de comunicación con el servicio de indicadores.")
    except Exception:
        raise RuntimeError("No fue posible procesar los datos económicos recibidos.")


def obtener_clima_ciudad(ciudad: str) -> dict:
    ciudad_limpia = _validar_texto_consulta(ciudad, "ciudad")
    try:
        geo_resp = requests.get(
            URL_GEOCODING,
            params={"name": ciudad_limpia, "count": 1, "language": "es"},
            timeout=TIMEOUT_SEGUNDOS,
            headers={"User-Agent": "EcoTechApp/1.0"},
        )
        if geo_resp.status_code != 200:
            raise RuntimeError(f"Error al buscar la ubicación (código HTTP {geo_resp.status_code}).")

        geo_data = geo_resp.json()
        resultados = geo_data.get("results") or []
        if not resultados:
            raise ValueError("No se encontró información de ubicación para la ciudad indicada.")

        ubicacion = resultados[0]
        lat = ubicacion.get("latitude")
        lon = ubicacion.get("longitude")
        nombre_resuelto = ubicacion.get("name", ciudad_limpia)
        pais = ubicacion.get("country", "")

        clima_resp = requests.get(
            URL_CLIMA,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code",
            },
            timeout=TIMEOUT_SEGUNDOS,
            headers={"User-Agent": "EcoTechApp/1.0"},
        )
        if clima_resp.status_code != 200:
            raise RuntimeError(f"Error al consultar el clima (código HTTP {clima_resp.status_code}).")

        clima_data = clima_resp.json()
        actual = clima_data.get("current") or {}
        if "temperature_2m" not in actual:
            raise RuntimeError("La respuesta climática no incluye los campos esperados.")

        return {
            "ciudad": nombre_resuelto,
            "pais": pais,
            "temperatura_c": actual.get("temperature_2m"),
            "humedad_pct": actual.get("relative_humidity_2m"),
            "codigo_clima": actual.get("weather_code"),
        }
    except requests.exceptions.Timeout:
        raise RuntimeError("Tiempo de espera agotado al consultar el servicio de clima.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Error de conexión de red al consultar el servicio de clima.")
    except ValueError:
        raise
    except requests.exceptions.RequestException:
        raise RuntimeError("Error de comunicación con el servicio de clima.")
    except Exception:
        raise RuntimeError("No fue posible procesar los datos climáticos recibidos.")