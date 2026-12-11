"""Cliente HTTP del API de predicción y manejo de sus errores.

La web app no carga el modelo: todas las predicciones se piden al API por
HTTP. Cada tipo de falla se convierte en una excepción con un mensaje claro
en español, que la vista muestra al usuario.
"""

from datetime import datetime
from typing import Any

import requests

from core import config as cfg

FORMATO_API = "%Y-%m-%d %H:%M:%S"
FORMATO_PANTALLA = "%d/%m/%Y - %H:%M:%S"


class ErrorAPI(Exception):
    """Error genérico al consultar el API."""


class ErrorConexionAPI(ErrorAPI):
    """El API no está corriendo o no se puede alcanzar."""


class ErrorTiempoAPI(ErrorAPI):
    """El API tardó más que el tiempo de espera configurado."""


class ErrorValidacionAPI(ErrorAPI):
    """El API rechazó los datos (respuesta 422)."""


def _mensajes_detalle(cuerpo: Any) -> list[str]:
    """Extrae los mensajes del campo detail de una respuesta de error.

    Args:
        cuerpo: JSON de la respuesta (lista de errores o texto).

    Returns:
        Mensajes legibles, uno por error.
    """
    detalle = cuerpo.get("detail") if isinstance(cuerpo, dict) else cuerpo
    if isinstance(detalle, list):
        return [
            d.get("msg", str(d)) if isinstance(d, dict) else str(d)
            for d in detalle
        ]
    return [str(detalle)]


def _enviar(ruta: str, cuerpo: Any) -> Any:
    """Envía un POST al API y traduce los errores a excepciones propias.

    Args:
        ruta: Ruta del endpoint, por ejemplo "/predict_one_row".
        cuerpo: Datos que se envían como JSON.

    Returns:
        JSON de la respuesta exitosa.

    Raises:
        ErrorConexionAPI: Si el API no está corriendo.
        ErrorTiempoAPI: Si el API tarda demasiado en responder.
        ErrorValidacionAPI: Si el API responde 422.
        ErrorAPI: Para cualquier otra respuesta de error.
    """
    url = f"{cfg.API_URL}{ruta}"
    try:
        respuesta = requests.post(
            url, json=cuerpo, timeout=cfg.TIEMPO_ESPERA_API
        )
    except requests.exceptions.Timeout as error:
        raise ErrorTiempoAPI(
            f"El API tardó más de {cfg.TIEMPO_ESPERA_API} segundos en "
            "responder. Espere un momento e intente de nuevo."
        ) from error
    except requests.exceptions.ConnectionError as error:
        raise ErrorConexionAPI(
            f"No se pudo conectar con el API de predicción en {cfg.API_URL}."
            " Verifique que esté corriendo (uvicorn app.main:app) o revise "
            "la variable de entorno SALES_API_URL."
        ) from error

    try:
        datos = respuesta.json()
    except ValueError:
        datos = respuesta.text

    if respuesta.status_code == 422:
        raise ErrorValidacionAPI(
            "El API rechazó los datos (error 422): "
            + " ".join(_mensajes_detalle(datos))
        )
    if not respuesta.ok:
        raise ErrorAPI(
            f"El API respondió con un error ({respuesta.status_code}): "
            + " ".join(_mensajes_detalle(datos))
        )
    return datos


def predecir_una(fila: dict) -> dict:
    """Pide al API la predicción de un par tienda-producto.

    Args:
        fila: Columnas de entrada del par (tipos nativos de Python).

    Returns:
        Respuesta con uuid, item_cnt_month y timestamp.
    """
    return _enviar("/predict_one_row", fila)


def predecir_varias(filas: list[dict]) -> list[dict]:
    """Pide al API la predicción de varios pares en una sola solicitud.

    Args:
        filas: Lista de pares con sus columnas de entrada.

    Returns:
        Un resultado por par, en el mismo orden, con uuid, item_cnt_month,
        timestamp y error.
    """
    return _enviar("/predict_multiple_rows", filas)


def formatear_fecha(timestamp: str) -> str:
    """Convierte la fecha del API al formato de la pantalla.

    Args:
        timestamp: Fecha con formato YYYY-MM-DD HH:MM:SS.

    Returns:
        Fecha con formato dd/mm/aaaa - HH:mm:ss.
    """
    return datetime.strptime(timestamp, FORMATO_API).strftime(FORMATO_PANTALLA)
