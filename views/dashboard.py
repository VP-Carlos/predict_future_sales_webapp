"""Vista Dashboard: analítica de las ventas históricas.

Funciona sin el API: solo usa los archivos agregados de data/.
"""

import streamlit as st

from components import filtros, graficas, kpis
from core import config as cfg
from services import data

TOP_N = 15


def mostrar() -> None:
    """Arma la pantalla del Dashboard."""
    st.title("Dashboard de ventas")
    st.caption(
        "Ventas netas (unidades vendidas menos devoluciones) de enero 2013 "
        "a octubre 2015, con la limpieza del EDA: tiendas duplicadas "
        "unificadas y transacciones extremas eliminadas."
    )

    total = data.ventas_agregadas()
    tiendas = data.cargar_tiendas()
    seleccion_tiendas, seleccion_categorias, rango = filtros.dibujar_filtros(
        tiendas, data.cargar_categorias()
    )
    filtrado = data.filtrar(
        total, seleccion_tiendas, seleccion_categorias, rango
    )
    filtros_activos = bool(
        seleccion_tiendas
        or seleccion_categorias
        or rango != (0, cfg.ULTIMO_MES_HISTORICO)
    )

    indicadores = data.calcular_kpis(filtrado, total, rango[1] - rango[0] + 1)
    tienda_top = indicadores["tienda_top"]["valor"]
    kpis.dibujar_kpis(
        indicadores,
        tiendas.at[tienda_top, "etiqueta"] if tienda_top is not None else None,
        filtros_activos,
    )

    if filtrado.empty:
        st.info("No hay ventas con los filtros elegidos.")
        return

    graficas.serie_mensual(data.serie_mensual(filtrado, rango))
    graficas.ventas_por_tienda(data.ventas_por_tienda(filtrado))
    graficas.ventas_por_categoria(data.ventas_por_categoria(filtrado, TOP_N))
    graficas.productos_mas_vendidos(
        data.productos_mas_vendidos(
            tuple(seleccion_tiendas),
            tuple(seleccion_categorias),
            rango,
            TOP_N,
        )
    )
    graficas.heatmap_tienda_mes(data.matriz_tienda_mes(filtrado, rango))
    graficas.estacionalidad(data.estacionalidad(filtrado))

    with st.expander("Datos filtrados (mes, tienda y categoría)"):
        st.dataframe(
            data.tabla_detalle(filtrado),
            hide_index=True,
            column_config={
                cfg.COLUMNAS_ES["unidades"]: st.column_config.NumberColumn(
                    format="%,.0f"
                ),
                cfg.COLUMNAS_ES["ingresos"]: st.column_config.NumberColumn(
                    format="%,.2f"
                ),
            },
        )
