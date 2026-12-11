"""Modales con los resultados de la predicción y mensajes de error."""

import pandas as pd
import streamlit as st

from services.api import (
    ErrorAPI,
    ErrorConexionAPI,
    ErrorTiempoAPI,
    ErrorValidacionAPI,
)


@st.dialog("Resultado de la predicción", width="medium")
def modal_un_par(
    unidades: float, fecha: str, uuid: str, descripcion: str
) -> None:
    """Modal con la predicción de una combinación tienda-producto.

    Args:
        unidades: Ventas estimadas del mes (item_cnt_month).
        fecha: Fecha y hora de la solicitud (dd/mm/aaaa - HH:mm:ss).
        uuid: Identificador de la solicitud.
        descripcion: Texto con el mes, la tienda y el producto.
    """
    st.markdown(descripcion)
    st.metric("Ventas estimadas del mes", f"{unidades:,.2f} unidades")
    st.markdown(f"**Fecha y hora de la solicitud:** {fecha}")
    st.markdown("**UUID de la solicitud:**")
    st.code(uuid, language=None)


@st.dialog("Resultado de la predicción de varios pares", width="large")
def modal_varios_pares(tabla: pd.DataFrame) -> None:
    """Modal con una tabla de resultados, una fila por par.

    Args:
        tabla: Columnas Par, Tienda, Producto, Predicción (unidades),
            Fecha, UUID y Error.
    """
    errores = int(tabla["Error"].notna().sum())
    st.markdown(
        f"Se predijeron **{len(tabla) - errores} de {len(tabla)}** pares."
    )
    st.dataframe(
        tabla.fillna({"Error": ""}),
        hide_index=True,
        column_config={
            "Predicción (unidades)": st.column_config.NumberColumn(
                format="%.2f"
            ),
        },
    )


def mostrar_error(error: ErrorAPI) -> None:
    """Muestra un mensaje claro según el tipo de falla del API.

    Args:
        error: Excepción generada por services.api.
    """
    if isinstance(error, ErrorConexionAPI):
        titulo, icono = "Sin conexión.", ":material/cloud_off:"
    elif isinstance(error, ErrorTiempoAPI):
        titulo, icono = "Tiempo de espera agotado.", ":material/timer_off:"
    elif isinstance(error, ErrorValidacionAPI):
        titulo, icono = "Datos rechazados.", ":material/block:"
    else:
        titulo, icono = "Error del API.", ":material/error:"
    st.error(f"**{titulo}** {error}", icon=icono)


def mostrar_incoherencias(errores: list[str]) -> None:
    """Lista las combinaciones imposibles que impiden predecir.

    Args:
        errores: Mensajes de services.data.validar_coherencia.
    """
    st.warning(
        "**Corrija estos datos antes de predecir:**\n\n"
        + "\n".join(f"- {e}" for e in errores),
        icon=":material/warning:",
    )
