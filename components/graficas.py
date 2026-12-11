"""Gráficas del Dashboard con Plotly.

Cada función dibuja una gráfica a todo el ancho. Las trazas no fijan
colores: Streamlit les aplica la paleta del tema activo definida en
.streamlit/config.toml (chartCategoricalColors para series y barras,
chartSequentialColors para el heatmap), junto con el fondo, la tipografía
y la cuadrícula. Así las gráficas cambian de paleta en el momento en que el
usuario cambia entre el tema claro y el oscuro.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

CONFIG_PLOTLY = {"displaylogo": False}
LARGO_ETIQUETA = 55


def _recortar(texto: str) -> str:
    """Acorta una etiqueta larga para que quepa en el eje.

    Args:
        texto: Etiqueta original.

    Returns:
        Etiqueta de hasta LARGO_ETIQUETA caracteres.
    """
    if len(texto) <= LARGO_ETIQUETA:
        return texto
    return texto[: LARGO_ETIQUETA - 3] + "..."


def _mostrar(fig: go.Figure, titulo: str, alto: int) -> None:
    """Aplica el formato común y dibuja la figura con el tema activo.

    Args:
        fig: Figura de Plotly.
        titulo: Título de la gráfica.
        alto: Alto en píxeles.
    """
    fig.update_layout(
        title={"text": titulo, "x": 0, "font": {"size": 17}},
        height=alto,
        margin={"l": 10, "r": 20, "t": 70, "b": 10},
        showlegend=False,
    )
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    st.plotly_chart(fig, theme="streamlit", config=CONFIG_PLOTLY)


def serie_mensual(serie: pd.DataFrame) -> None:
    """Evolución mensual de unidades e ingresos en dos paneles.

    Args:
        serie: Salida de services.data.serie_mensual.
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=("Unidades vendidas", "Ingresos (millones de rublos)"),
    )
    fig.add_trace(
        go.Scatter(
            x=serie["fecha"],
            y=serie["unidades"],
            mode="lines+markers",
            line={"width": 2.5},
            name="Unidades",
            customdata=serie["nombre"],
            hovertemplate="%{customdata}<br>%{y:,.0f} unidades<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=serie["fecha"],
            y=serie["ingresos"] / 1e6,
            mode="lines+markers",
            line={"width": 2.5},
            name="Ingresos",
            customdata=serie["nombre"],
            hovertemplate="%{customdata}<br>%{y:,.1f} millones<extra></extra>",
        ),
        row=2,
        col=1,
    )
    # Unas 12 marcas en el eje, con el nombre del mes en español
    marcas = serie.iloc[:: max(1, len(serie) // 12)]
    fig.update_xaxes(
        tickvals=marcas["fecha"],
        ticktext=[n.replace(" ", "<br>") for n in marcas["nombre"]],
    )
    _mostrar(fig, "1. Evolución mensual de las ventas", 560)


def _barras(etiquetas: pd.Series, valores: pd.Series) -> go.Bar:
    """Crea barras horizontales de unidades con la mayor arriba.

    Args:
        etiquetas: Nombre de cada barra.
        valores: Unidades de cada barra, ordenadas de mayor a menor.

    Returns:
        Traza de barras de Plotly.
    """
    return go.Bar(
        y=[_recortar(e) for e in etiquetas][::-1],
        x=list(valores)[::-1],
        orientation="h",
        customdata=list(etiquetas)[::-1],
        texttemplate="%{x:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{customdata}<br>%{x:,.0f} unidades<extra></extra>",
    )


def _grafica_barras(
    etiquetas: pd.Series, valores: pd.Series, titulo: str, alto_barra: int
) -> None:
    """Dibuja una gráfica de barras horizontales de unidades.

    Args:
        etiquetas: Nombre de cada barra.
        valores: Unidades de cada barra, ordenadas de mayor a menor.
        titulo: Título de la gráfica.
        alto_barra: Alto en píxeles de cada barra.
    """
    fig = go.Figure(_barras(etiquetas, valores))
    fig.update_xaxes(title="Unidades vendidas")
    _mostrar(fig, titulo, max(320, alto_barra * len(valores) + 120))


def ventas_por_tienda(por_tienda: pd.DataFrame) -> None:
    """Barras de unidades por tienda, ordenadas de mayor a menor.

    Args:
        por_tienda: Salida de services.data.ventas_por_tienda.
    """
    _grafica_barras(
        por_tienda["tienda"],
        por_tienda["unidades"],
        "2. Ventas por tienda",
        24,
    )


def ventas_por_categoria(por_categoria: pd.DataFrame) -> None:
    """Barras de unidades de las categorías con más ventas.

    Args:
        por_categoria: Salida de services.data.ventas_por_categoria.
    """
    _grafica_barras(
        por_categoria["categoria"],
        por_categoria["unidades"],
        "3a. Ventas por categoría (15 principales)",
        26,
    )


def productos_mas_vendidos(top: pd.DataFrame) -> None:
    """Barras de unidades de los productos más vendidos.

    Args:
        top: Salida de services.data.productos_mas_vendidos.
    """
    _grafica_barras(
        top["producto"],
        top["unidades"],
        "3b. Productos más vendidos (15 principales)",
        26,
    )


def heatmap_tienda_mes(matriz: pd.DataFrame) -> None:
    """Heatmap de unidades por tienda y mes.

    Args:
        matriz: Salida de services.data.matriz_tienda_mes.
    """
    fig = go.Figure(
        go.Heatmap(
            z=matriz.to_numpy(),
            x=matriz.columns,
            y=[_recortar(t) for t in matriz.index],
            customdata=[[t] * matriz.shape[1] for t in matriz.index],
            colorbar={"title": {"text": "Unidades"}},
            xgap=1,
            ygap=1,
            hovertemplate="%{customdata}<br>%{x}: %{z:,.0f} unidades"
            "<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, tickangle=-45)
    _mostrar(
        fig,
        "4. Heatmap de ventas por tienda y mes (vacío: sin ventas)",
        max(320, 20 * len(matriz) + 160),
    )


def estacionalidad(promedio: pd.DataFrame) -> None:
    """Promedio de unidades e ingresos por mes del año en dos paneles.

    Args:
        promedio: Salida de services.data.estacionalidad.
    """
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=(
            "Unidades promedio por mes",
            "Ingresos promedio por mes (millones de rublos)",
        ),
    )
    fig.add_trace(
        go.Bar(
            x=promedio["nombre"],
            y=promedio["unidades"],
            hovertemplate="%{x}: %{y:,.0f} unidades<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=promedio["nombre"],
            y=promedio["ingresos"] / 1e6,
            hovertemplate="%{x}: %{y:,.1f} millones<extra></extra>",
        ),
        row=1,
        col=2,
    )
    _mostrar(fig, "5. Estacionalidad: promedio de ventas por mes del año", 420)
