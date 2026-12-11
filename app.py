"""Entrada de la web app: configuración de página, menú y vista activa.

Se ejecuta con:

    streamlit run app.py
"""

import streamlit as st

from components import estilos, menu
from views import dashboard, prediccion

st.set_page_config(
    page_title="Predict Future Sales",
    page_icon=":material/storefront:",
    layout="wide",
)
estilos.aplicar_estilos()

VISTAS = {"dashboard": dashboard.mostrar, "prediccion": prediccion.mostrar}
VISTAS[menu.dibujar_menu()]()
