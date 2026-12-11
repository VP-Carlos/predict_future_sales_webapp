"""Tarjetas de KPIs del Dashboard."""

from typing import Any

import streamlit as st


def _delta(variacion: float | None, filtros_activos: bool) -> str | None:
    """Texto de la variación porcentual contra el total.

    Args:
        variacion: Variación en porcentaje, o None si no se puede calcular.
        filtros_activos: Si hay algún filtro aplicado.

    Returns:
        Texto como "-12.3% vs total", o None si no hay filtros.
    """
    if not filtros_activos or variacion is None:
        return None
    return f"{variacion:+.1f}% vs total"


def dibujar_kpis(
    kpis: dict[str, dict[str, Any]],
    nombre_tienda: str | None,
    filtros_activos: bool,
) -> None:
    """Dibuja los cuatro KPIs en una fila.

    Args:
        kpis: Resultado de services.data.calcular_kpis.
        nombre_tienda: Etiqueta "ID · nombre" de la tienda con más ventas.
        filtros_activos: Si hay filtros, cada KPI muestra su variación
            porcentual contra el total.
    """
    columnas = st.columns(4)
    columnas[0].metric(
        "Unidades vendidas",
        f"{kpis['unidades']['valor']:,.0f}",
        _delta(kpis["unidades"]["variacion"], filtros_activos),
        delta_color="off",
        border=True,
        help="Ventas netas: unidades vendidas menos devoluciones.",
    )
    columnas[1].metric(
        "Ingresos (millones de rublos)",
        f"{kpis['ingresos']['valor'] / 1e6:,.1f}",
        _delta(kpis["ingresos"]["variacion"], filtros_activos),
        delta_color="off",
        border=True,
        help="Suma de precio por cantidad de cada transacción.",
    )
    columnas[2].metric(
        "Ventas mensuales promedio",
        f"{kpis['promedio_mensual']['valor']:,.0f}",
        _delta(kpis["promedio_mensual"]["variacion"], filtros_activos),
        delta_color="off",
        border=True,
        help="Unidades vendidas divididas entre los meses del rango.",
    )
    tienda = kpis["tienda_top"]
    columnas[3].metric(
        "Tienda con más ventas",
        nombre_tienda or "Sin ventas",
        _delta(tienda["variacion"], filtros_activos),
        delta_color="off",
        border=True,
        help=f"{nombre_tienda}: {tienda['unidades']:,.0f} unidades. La "
        "variación compara sus unidades con las de la tienda líder sin "
        "filtros.",
    )
