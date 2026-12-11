"""Vista Predicción: estimación con el API de una o varias combinaciones.

Necesita el API corriendo (core/config.py o variable SALES_API_URL).
"""

import pandas as pd
import streamlit as st

from components import formularios, resultados
from core import config as cfg
from services import api, data


def _descripcion(fila: dict) -> str:
    """Texto corto con el mes, la tienda y el producto de un par.

    Args:
        fila: Columnas del par.

    Returns:
        Descripción en Markdown.
    """
    tienda = data.cargar_tiendas().at[fila["shop_id"], "etiqueta"]
    producto = data.cargar_productos().at[fila["item_id"], "etiqueta"]
    return (
        f"**{data.nombre_mes(fila['date_block_num'])}** | "
        f"Tienda {tienda} | Producto {producto}"
    )


def _predecir_un_par() -> None:
    """Formulario de una combinación y botón Predecir."""
    fila, base = formularios.formulario_un_par()
    errores = data.validar_coherencia(fila, base)
    if errores:
        resultados.mostrar_incoherencias(errores)
    if st.button(
        "Predecir",
        type="primary",
        icon=":material/query_stats:",
        disabled=bool(errores),
        key="predecir_uno",
    ):
        try:
            with st.spinner("Consultando el API..."):
                respuesta = api.predecir_una(data.a_json(fila))
        except api.ErrorAPI as error:
            resultados.mostrar_error(error)
            return
        resultados.modal_un_par(
            respuesta["item_cnt_month"],
            api.formatear_fecha(respuesta["timestamp"]),
            respuesta["uuid"],
            _descripcion(fila),
        )


def _predecir_varios_pares() -> None:
    """Matriz de pares, botones + y - y botón Predecir n pares."""
    formularios.botones_matriz()
    pares = formularios.matriz_pares()
    errores = []
    for j, (fila, base) in enumerate(pares, start=1):
        errores += [
            f"Par {j}: {e}" for e in data.validar_coherencia(fila, base)
        ]
    if errores:
        resultados.mostrar_incoherencias(errores)
    if st.button(
        f"Predecir {len(pares)} pares",
        type="primary",
        icon=":material/query_stats:",
        disabled=bool(errores),
        key="predecir_varios",
    ):
        filas = [data.a_json(fila) for fila, _ in pares]
        try:
            with st.spinner("Consultando el API..."):
                respuesta = api.predecir_varias(filas)
        except api.ErrorAPI as error:
            resultados.mostrar_error(error)
            return
        tiendas = data.cargar_tiendas()
        productos = data.cargar_productos()
        tabla = pd.DataFrame(
            {
                "Par": [f"Par {j}" for j in range(1, len(filas) + 1)],
                "Tienda": [
                    tiendas.at[f["shop_id"], "etiqueta"] for f in filas
                ],
                "Producto": [
                    productos.at[f["item_id"], "etiqueta"] for f in filas
                ],
                "Predicción (unidades)": [
                    r["item_cnt_month"] for r in respuesta
                ],
                "Fecha": [
                    api.formatear_fecha(r["timestamp"]) for r in respuesta
                ],
                "UUID": [r["uuid"] for r in respuesta],
                "Error": [r["error"] for r in respuesta],
            }
        )
        resultados.modal_varios_pares(tabla)


def mostrar() -> None:
    """Arma la pantalla de Predicción."""
    st.title("Predicción de ventas mensuales")
    st.caption(
        "Estima las unidades que venderá un producto en una tienda en el "
        "mes elegido, con el modelo del proyecto #2 servido por el API "
        f"({cfg.API_URL})."
    )
    tab_uno, tab_varios = st.tabs(["Una combinación", "Varias combinaciones"])
    with tab_uno:
        _predecir_un_par()
    with tab_varios:
        _predecir_varios_pares()
