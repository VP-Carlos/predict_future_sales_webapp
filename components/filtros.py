"""Filtros del Dashboard en una fila horizontal."""

import pandas as pd
import streamlit as st

from core import config as cfg
from services.data import nombre_mes


def dibujar_filtros(
    tiendas: pd.DataFrame, categorias: pd.DataFrame
) -> tuple[list[int], list[int], tuple[int, int]]:
    """Dibuja los filtros de tienda, categoría y rango de meses.

    Args:
        tiendas: Catálogo de tiendas indexado por shop_id.
        categorias: Catálogo de categorías indexado por item_category_id.

    Returns:
        Tiendas elegidas, categorías elegidas (listas vacías significan
        todas) y el rango de meses (date_block_num inicial y final).
    """
    col_tienda, col_categoria, col_fecha = st.columns([1.2, 1.2, 1.6])
    seleccion_tiendas = col_tienda.multiselect(
        "Tienda",
        options=tiendas.index.tolist(),
        format_func=lambda t: tiendas.at[t, "etiqueta"],
        placeholder="Todas las tiendas",
        key="filtro_tiendas",
    )
    seleccion_categorias = col_categoria.multiselect(
        "Categoría de producto",
        options=categorias.index.tolist(),
        format_func=lambda c: categorias.at[c, "etiqueta"],
        placeholder="Todas las categorías",
        key="filtro_categorias",
    )
    rango = col_fecha.select_slider(
        "Rango de fechas",
        options=list(range(cfg.ULTIMO_MES_HISTORICO + 1)),
        value=(0, cfg.ULTIMO_MES_HISTORICO),
        format_func=lambda m: nombre_mes(m, corto=True),
        key="filtro_rango",
    )
    return seleccion_tiendas, seleccion_categorias, tuple(rango)
