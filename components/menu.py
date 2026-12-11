"""Menú lateral con una tarjeta por sección."""

import streamlit as st

from core import config as cfg


def dibujar_menu() -> str:
    """Dibuja el menú de la barra lateral.

    Cada sección se muestra como una tarjeta con ícono, nombre y una frase
    descriptiva (los estilos de tarjeta están en components/estilos.py).

    Returns:
        Clave de la sección elegida ("dashboard" o "prediccion").
    """
    secciones = {m["clave"]: m for m in cfg.MENU}
    with st.sidebar:
        st.markdown("## :material/storefront: Predict Future Sales")
        st.caption("Ventas mensuales de la cadena 1C Company")
        clave = st.radio(
            "Sección",
            options=list(secciones),
            format_func=lambda c: (
                f"{secciones[c]['icono']} **{secciones[c]['nombre']}**"
            ),
            captions=[m["descripcion"] for m in cfg.MENU],
            label_visibility="collapsed",
            key="menu",
        )
    return clave
