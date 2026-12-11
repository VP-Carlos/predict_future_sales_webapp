"""Carga de datos (con caché), filtros, agregaciones y variables del modelo.

Esta capa obtiene datos y hace cálculos, pero no dibuja nada.

Las variables de historial (lags y derivadas) se calculan con la misma
lógica de build_feature_matrix (predict_future_sales/features.py del
proyecto #2): una cuadrícula mensual de tiendas activas por productos
vendidos, con el objetivo recortado a [0, 20], y toda variable del mes m
calculada solo con los meses anteriores a m.
"""

import json
import math
import re
from dataclasses import dataclass
from typing import Any

import pandas as pd
import streamlit as st

from core import config as cfg

# --- Etiquetas ---------------------------------------------------------------


def nombre_mes(mes: int, corto: bool = False) -> str:
    """Convierte un date_block_num en texto.

    Args:
        mes: Mes consecutivo (0 = enero de 2013).
        corto: Si es True usa la abreviatura del mes ("Nov 2015").

    Returns:
        Nombre del mes y año, por ejemplo "Noviembre 2015".
    """
    nombres = cfg.MESES_CORTOS if corto else cfg.MESES_ES
    return f"{nombres[mes % 12]} {cfg.ANIO_INICIAL + mes // 12}"


def fecha_mes(mes: int) -> pd.Timestamp:
    """Devuelve el primer día del mes correspondiente a un date_block_num.

    Args:
        mes: Mes consecutivo (0 = enero de 2013).

    Returns:
        Fecha del primer día del mes.
    """
    return pd.Timestamp(
        year=cfg.ANIO_INICIAL + mes // 12, month=mes % 12 + 1, day=1
    )


def _tipo_y_subtipo(nombre: str) -> tuple[str, str | None]:
    """Separa un nombre de categoría en tipo y subtipo (como features.py).

    Args:
        nombre: Nombre de la categoría con formato "Tipo - Subtipo".

    Returns:
        Tipo sin el texto entre paréntesis final, y subtipo o None.
    """
    partes = nombre.split(" - ", 1)
    tipo = re.sub(r"\s*\(.*\)$", "", partes[0]).strip()
    subtipo = partes[1].strip() if len(partes) > 1 else None
    return tipo, subtipo


# --- Carga de archivos -------------------------------------------------------


@st.cache_data(show_spinner=False)
def cargar_tiendas() -> pd.DataFrame:
    """Catálogo de tiendas vigentes (sin los IDs unificados 0, 1 y 11).

    Returns:
        Tiendas indexadas por shop_id, con nombre, ciudad y etiqueta.
    """
    tiendas = pd.read_csv(cfg.RUTA_TIENDAS)
    tiendas["shop_city"] = tiendas["shop_city"].astype(object)
    tiendas["shop_city"] = tiendas["shop_city"].where(
        tiendas["shop_city"].notna(), None
    )
    tiendas["etiqueta"] = (
        tiendas["shop_id"].astype(str) + " · " + tiendas["shop_name"]
    )
    return tiendas.set_index("shop_id")


@st.cache_data(show_spinner=False)
def cargar_categorias() -> pd.DataFrame:
    """Catálogo de categorías con su nombre en español.

    Returns:
        Categorías indexadas por item_category_id, con tipo y subtipo
        originales (los que espera el API) y en español.
    """
    categorias = pd.read_csv(cfg.RUTA_CATEGORIAS)
    categorias = categorias.astype(object).where(categorias.notna(), None)
    categorias["item_category_id"] = categorias["item_category_id"].astype(int)
    categorias["nombre_es"] = categorias["item_category_id"].map(
        cfg.CATEGORIAS_ES
    )
    partes = categorias["nombre_es"].map(_tipo_y_subtipo)
    categorias["tipo_es"] = partes.str[0]
    categorias["subtipo_es"] = partes.str[1]
    categorias["etiqueta"] = (
        categorias["item_category_id"].astype(str)
        + " · "
        + categorias["nombre_es"]
    )
    return categorias.set_index("item_category_id")


@st.cache_data(show_spinner=False)
def cargar_productos() -> pd.DataFrame:
    """Catálogo de productos con su categoría y primer mes de venta.

    Returns:
        Productos indexados por item_id; primer_mes es NaN si el producto
        nunca se vendió.
    """
    productos = pd.read_parquet(cfg.RUTA_PRODUCTOS)
    productos["primer_mes"] = productos["primer_mes"].astype("float")
    productos["etiqueta"] = (
        productos["item_id"].astype(str) + " · " + productos["item_name"]
    )
    return productos.set_index("item_id")


@st.cache_data(show_spinner=False)
def cargar_tipicos() -> dict[str, Any]:
    """Combinación típica y rangos observados (scripts/generar_datos.py).

    Returns:
        Diccionario con la tienda, categoría, producto y mes típicos, y la
        mediana, mínimo y máximo de cada variable continua.
    """
    return json.loads(cfg.RUTA_TIPICOS.read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False)
def cargar_ventas() -> pd.DataFrame:
    """Ventas netas e ingresos por mes, tienda y producto.

    Se usa cache_resource (y no cache_data) porque la tabla tiene 1.6
    millones de filas y no se modifica: así no se copia en cada
    interacción.

    Returns:
        Tabla con date_block_num, shop_id, item_id, item_category_id,
        unidades e ingresos.
    """
    return pd.read_parquet(cfg.RUTA_VENTAS)


# --- Dashboard ---------------------------------------------------------------


@st.cache_data(show_spinner=False)
def ventas_agregadas() -> pd.DataFrame:
    """Ventas por mes, tienda y categoría (base del Dashboard).

    Returns:
        Unidades e ingresos por date_block_num, shop_id e
        item_category_id.
    """
    return (
        cargar_ventas()
        .groupby(
            ["date_block_num", "shop_id", "item_category_id"], observed=True
        )[["unidades", "ingresos"]]
        .sum()
        .astype({"unidades": "float64"})
        .reset_index()
    )


def filtrar(
    datos: pd.DataFrame,
    tiendas: list[int],
    categorias: list[int],
    rango: tuple[int, int],
) -> pd.DataFrame:
    """Aplica los filtros del Dashboard.

    Args:
        datos: Tabla con date_block_num, shop_id e item_category_id.
        tiendas: Tiendas elegidas; vacío significa todas.
        categorias: Categorías elegidas; vacío significa todas.
        rango: Primer y último mes (date_block_num) incluidos.

    Returns:
        Filas que cumplen los filtros.
    """
    filas = datos["date_block_num"].between(*rango)
    if tiendas:
        filas &= datos["shop_id"].isin(tiendas)
    if categorias:
        filas &= datos["item_category_id"].isin(categorias)
    return datos[filas]


def calcular_kpis(
    filtrado: pd.DataFrame, total: pd.DataFrame, n_meses: int
) -> dict[str, dict[str, Any]]:
    """Calcula los KPIs filtrados y su variación contra el total.

    Args:
        filtrado: Ventas con los filtros aplicados.
        total: Ventas de todo el periodo, sin filtros.
        n_meses: Número de meses del rango elegido.

    Returns:
        Para cada KPI, su valor, el valor total y la variación porcentual.
    """
    meses_totales = total["date_block_num"].nunique()

    def variacion(valor: float, referencia: float) -> float | None:
        return (valor / referencia - 1) * 100 if referencia else None

    def tienda_top(datos: pd.DataFrame) -> tuple[int | None, float]:
        por_tienda = datos.groupby("shop_id")["unidades"].sum()
        if por_tienda.empty:
            return None, 0.0
        return int(por_tienda.idxmax()), float(por_tienda.max())

    unidades = float(filtrado["unidades"].sum())
    unidades_total = float(total["unidades"].sum())
    ingresos = float(filtrado["ingresos"].sum())
    ingresos_total = float(total["ingresos"].sum())
    promedio = unidades / n_meses if n_meses else 0.0
    promedio_total = unidades_total / meses_totales
    tienda, unidades_tienda = tienda_top(filtrado)
    _, unidades_tienda_total = tienda_top(total)
    return {
        "unidades": {
            "valor": unidades,
            "variacion": variacion(unidades, unidades_total),
        },
        "ingresos": {
            "valor": ingresos,
            "variacion": variacion(ingresos, ingresos_total),
        },
        "promedio_mensual": {
            "valor": promedio,
            "variacion": variacion(promedio, promedio_total),
        },
        "tienda_top": {
            "valor": tienda,
            "unidades": unidades_tienda,
            "variacion": variacion(unidades_tienda, unidades_tienda_total),
        },
    }


def serie_mensual(datos: pd.DataFrame, rango: tuple[int, int]) -> pd.DataFrame:
    """Unidades e ingresos por mes, incluidos los meses sin ventas.

    Args:
        datos: Ventas filtradas.
        rango: Primer y último mes del filtro.

    Returns:
        Una fila por mes con fecha, unidades e ingresos.
    """
    meses = range(rango[0], rango[1] + 1)
    serie = (
        datos.groupby("date_block_num")[["unidades", "ingresos"]]
        .sum()
        .reindex(meses, fill_value=0)
        .reset_index()
    )
    serie["fecha"] = serie["date_block_num"].map(fecha_mes)
    serie["nombre"] = serie["date_block_num"].map(
        lambda m: nombre_mes(m, corto=True)
    )
    return serie


def ventas_por_tienda(datos: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por tienda, ordenados de mayor a menor.

    Args:
        datos: Ventas filtradas.

    Returns:
        Una fila por tienda con su etiqueta "ID · nombre".
    """
    tiendas = cargar_tiendas()
    por_tienda = (
        datos.groupby("shop_id")[["unidades", "ingresos"]]
        .sum()
        .sort_values("unidades", ascending=False)
        .reset_index()
    )
    por_tienda["tienda"] = por_tienda["shop_id"].map(tiendas["etiqueta"])
    return por_tienda


def ventas_por_categoria(datos: pd.DataFrame, n: int) -> pd.DataFrame:
    """Las n categorías con más unidades vendidas.

    Args:
        datos: Ventas filtradas.
        n: Número de categorías.

    Returns:
        Una fila por categoría con su nombre en español.
    """
    categorias = cargar_categorias()
    por_categoria = (
        datos.groupby("item_category_id")[["unidades", "ingresos"]]
        .sum()
        .nlargest(n, "unidades")
        .reset_index()
    )
    por_categoria["categoria"] = por_categoria["item_category_id"].map(
        categorias["etiqueta"]
    )
    return por_categoria


@st.cache_data(show_spinner=False)
def productos_mas_vendidos(
    tiendas: tuple[int, ...],
    categorias: tuple[int, ...],
    rango: tuple[int, int],
    n: int,
) -> pd.DataFrame:
    """Los n productos con más unidades vendidas según los filtros.

    Args:
        tiendas: Tiendas elegidas; vacío significa todas.
        categorias: Categorías elegidas; vacío significa todas.
        rango: Primer y último mes incluidos.
        n: Número de productos.

    Returns:
        Una fila por producto con su etiqueta "ID · nombre".
    """
    ventas = filtrar(cargar_ventas(), list(tiendas), list(categorias), rango)
    productos = cargar_productos()
    top = (
        ventas.groupby("item_id")[["unidades", "ingresos"]]
        .sum()
        .nlargest(n, "unidades")
        .reset_index()
    )
    top["unidades"] = top["unidades"].astype("float64")
    top["producto"] = top["item_id"].map(productos["etiqueta"])
    return top


def matriz_tienda_mes(
    datos: pd.DataFrame, rango: tuple[int, int]
) -> pd.DataFrame:
    """Unidades por tienda (filas) y mes (columnas).

    Args:
        datos: Ventas filtradas.
        rango: Primer y último mes del filtro.

    Returns:
        Matriz con las tiendas ordenadas por ventas totales; NaN si la
        tienda no vendió en el mes.
    """
    tiendas = cargar_tiendas()
    matriz = datos.pivot_table(
        index="shop_id",
        columns="date_block_num",
        values="unidades",
        aggfunc="sum",
    ).reindex(columns=range(rango[0], rango[1] + 1))
    matriz = matriz.loc[matriz.sum(axis=1).sort_values(ascending=False).index]
    matriz.index = matriz.index.map(tiendas["etiqueta"])
    matriz.columns = [nombre_mes(m, corto=True) for m in matriz.columns]
    return matriz


def estacionalidad(datos: pd.DataFrame) -> pd.DataFrame:
    """Promedio de unidades e ingresos por mes del año.

    Primero se suman las ventas de cada mes y después se promedia cada mes
    del año entre los años disponibles en el filtro.

    Args:
        datos: Ventas filtradas.

    Returns:
        Una fila por mes del año (1 a 12) con los promedios.
    """
    mensual = datos.groupby("date_block_num")[["unidades", "ingresos"]].sum()
    mensual["mes"] = mensual.index % 12 + 1
    promedio = mensual.groupby("mes")[["unidades", "ingresos"]].mean()
    promedio["nombre"] = [cfg.MESES_CORTOS[m - 1] for m in promedio.index]
    return promedio.reset_index()


def tabla_detalle(datos: pd.DataFrame) -> pd.DataFrame:
    """Datos filtrados con nombres de columnas en español.

    Args:
        datos: Ventas filtradas por mes, tienda y categoría.

    Returns:
        Tabla lista para mostrar.
    """
    tiendas = cargar_tiendas()
    categorias = cargar_categorias()
    tabla = datos.sort_values(
        ["date_block_num", "shop_id", "item_category_id"]
    ).copy()
    tabla["fecha"] = tabla["date_block_num"].map(nombre_mes)
    tabla["tienda"] = tabla["shop_id"].map(tiendas["etiqueta"])
    tabla["categoria"] = tabla["item_category_id"].map(categorias["etiqueta"])
    tabla = tabla[["fecha", "tienda", "categoria", "unidades", "ingresos"]]
    return tabla.rename(columns=cfg.COLUMNAS_ES).reset_index(drop=True)


# --- Historial para la predicción --------------------------------------------


@dataclass(frozen=True)
class Historial:
    """Tablas mensuales precalculadas para obtener las variables del modelo.

    Attributes:
        ventas_par: Ventas recortadas a [0, 20] por (tienda, producto, mes).
        tiendas_mes: Tiendas activas (con ventas) en cada mes.
        productos_mes: Productos vendidos en cada mes.
        suma_producto: Suma de ventas recortadas por (producto, mes).
        suma_tienda: Suma de ventas recortadas por (tienda, mes).
        suma_tienda_cat: Suma de ventas recortadas por (tienda, categoría,
            mes).
        productos_cat_mes: Número de productos vendidos por (categoría,
            mes).
        precios: Precio promedio por (producto, mes).
        primer_mes_par: Primer mes con ventas de cada (tienda, producto).
    """

    ventas_par: pd.Series
    tiendas_mes: dict[int, frozenset[int]]
    productos_mes: dict[int, frozenset[int]]
    suma_producto: pd.Series
    suma_tienda: pd.Series
    suma_tienda_cat: pd.Series
    productos_cat_mes: pd.Series
    precios: pd.Series
    primer_mes_par: pd.Series


@st.cache_resource(show_spinner="Preparando el historial de ventas...")
def cargar_historial() -> Historial:
    """Precalcula las tablas mensuales que usan las variables del modelo.

    Returns:
        Objeto Historial (solo lectura, compartido entre sesiones).
    """
    ventas = cargar_ventas()
    recortado = ventas.assign(
        u=ventas["unidades"].clip(*cfg.RANGO_OBJETIVO).astype("float64")
    )
    por_mes = recortado.groupby("date_block_num")
    precios = pd.read_parquet(cfg.RUTA_PRECIOS)
    return Historial(
        ventas_par=recortado.set_index(
            ["shop_id", "item_id", "date_block_num"]
        )["u"].sort_index(),
        tiendas_mes={
            int(m): frozenset(g["shop_id"].unique()) for m, g in por_mes
        },
        productos_mes={
            int(m): frozenset(g["item_id"].unique()) for m, g in por_mes
        },
        suma_producto=recortado.groupby(["item_id", "date_block_num"])[
            "u"
        ].sum(),
        suma_tienda=recortado.groupby(["shop_id", "date_block_num"])[
            "u"
        ].sum(),
        suma_tienda_cat=recortado.groupby(
            ["shop_id", "item_category_id", "date_block_num"]
        )["u"].sum(),
        productos_cat_mes=recortado.groupby(
            ["item_category_id", "date_block_num"]
        )["item_id"].nunique(),
        precios=precios.set_index(["item_id", "date_block_num"])[
            "precio_medio"
        ].sort_index(),
        primer_mes_par=recortado.groupby(["shop_id", "item_id"])[
            "date_block_num"
        ].min(),
    )


def meses_prediccion() -> list[int]:
    """Meses que se pueden predecir: del 12 (primer mes con lag de 12) al 34.

    Returns:
        Lista de date_block_num.
    """
    return list(range(cfg.PRIMER_MES_PREDICCION, cfg.MES_TEST + 1))


def tiendas_validas(mes: int) -> list[int]:
    """Tiendas que se pueden elegir para predecir un mes.

    Una tienda es válida si tuvo ventas en el mes anterior: así se excluyen
    las tiendas cerradas o aún no abiertas. Las tiendas duplicadas (0, 1 y
    11) no aparecen porque se unificaron con 57, 58 y 10.

    Args:
        mes: Mes a predecir.

    Returns:
        IDs de tienda ordenados.
    """
    activas = cargar_historial().tiendas_mes.get(mes - 1, frozenset())
    return sorted(t for t in cargar_tiendas().index if t in activas)


def categorias_validas(mes: int) -> list[int]:
    """Categorías con al menos un producto válido para el mes.

    Args:
        mes: Mes a predecir.

    Returns:
        IDs de categoría ordenados.
    """
    productos = cargar_productos()
    lanzados = productos["primer_mes"].isna() | (
        productos["primer_mes"] <= mes
    )
    return sorted(
        int(c) for c in productos.loc[lanzados, "item_category_id"].unique()
    )


def productos_validos(mes: int, categoria: int) -> list[int]:
    """Productos de una categoría que se pueden elegir para un mes.

    Se excluyen los productos cuya primera venta es posterior al mes (aún
    no lanzados). Los productos que nunca se vendieron se permiten: son
    productos nuevos, como los 363 de test.csv.

    Args:
        mes: Mes a predecir.
        categoria: ID de la categoría elegida.

    Returns:
        IDs de producto ordenados.
    """
    productos = cargar_productos()
    filas = (productos["item_category_id"] == categoria) & (
        productos["primer_mes"].isna() | (productos["primer_mes"] <= mes)
    )
    return productos.index[filas].tolist()


def _valor(serie: pd.Series, llave: tuple) -> float | None:
    """Busca un valor en una serie con MultiIndex.

    Args:
        serie: Serie indexada por la llave.
        llave: Tupla con los valores del índice.

    Returns:
        El valor como float, o None si la llave no existe.
    """
    try:
        return float(serie.loc[llave])
    except KeyError:
        return None


def calcular_variables(mes: int, tienda: int, producto: int) -> dict:
    """Calcula las 20 columnas que espera el API para un par y un mes.

    Reproduce build_feature_matrix: un lag del mes k es None si el par no
    estaba en la cuadrícula de ese mes (tienda inactiva o producto sin
    ventas en la cadena), 0 si estaba pero no vendió, y la venta recortada
    a [0, 20] si vendió.

    Args:
        mes: Mes a predecir (date_block_num).
        tienda: ID de la tienda.
        producto: ID del producto.

    Returns:
        Diccionario con las columnas del API (tipos nativos de Python).
    """
    h = cargar_historial()
    info_producto = cargar_productos().loc[producto]
    categoria = int(info_producto["item_category_id"])
    info_categoria = cargar_categorias().loc[categoria]
    fila: dict[str, Any] = {
        "date_block_num": int(mes),
        "shop_id": int(tienda),
        "item_id": int(producto),
        "month": int(mes % 12 + 1),
        "item_category_id": categoria,
        "shop_city": cargar_tiendas().loc[tienda, "shop_city"],
        "item_cat_type": info_categoria["item_cat_type"],
        "item_cat_subtype": info_categoria["item_cat_subtype"],
    }

    for lag in cfg.LAGS:
        k = mes - lag
        valor = _valor(h.ventas_par, (tienda, producto, k))
        en_cuadricula = tienda in h.tiendas_mes.get(
            k, ()
        ) and producto in h.productos_mes.get(k, ())
        if valor is None and en_cuadricula:
            valor = 0.0
        fila[f"item_cnt_month_lag_{lag}"] = valor

    anterior = mes - 1
    n_tiendas = len(h.tiendas_mes.get(anterior, ()))
    n_productos = len(h.productos_mes.get(anterior, ()))
    tienda_activa = tienda in h.tiendas_mes.get(anterior, ())

    suma = _valor(h.suma_producto, (producto, anterior))
    fila["item_avg_cnt_lag_1"] = None if suma is None else suma / n_tiendas

    suma = _valor(h.suma_tienda, (tienda, anterior))
    fila["shop_avg_cnt_lag_1"] = (
        suma / n_productos if tienda_activa and suma is not None else None
    )

    n_cat = _valor(h.productos_cat_mes, (categoria, anterior))
    suma = _valor(h.suma_tienda_cat, (tienda, categoria, anterior)) or 0.0
    fila["shop_cat_avg_cnt_lag_1"] = (
        suma / n_cat if tienda_activa and n_cat else None
    )

    # Último precio promedio conocido en los meses anteriores al mes
    precio = None
    if producto in h.precios.index.get_level_values(0):
        previos = h.precios.loc[producto]
        previos = previos[previos.index < mes]
        if not previos.empty:
            precio = float(previos.iloc[-1])
    fila["item_price_last"] = precio

    primer = info_producto["primer_mes"]
    nuevo = math.isnan(primer) or primer >= mes
    fila["item_age"] = 0 if math.isnan(primer) else int(max(mes - primer, 0))
    fila["item_is_new"] = int(nuevo)
    primer_par = _valor(h.primer_mes_par, (tienda, producto))
    fila["shop_item_is_new"] = int(primer_par is None or primer_par >= mes)
    return {col: fila[col] for col in cfg.COLUMNAS_API}


# --- Reglas de edición y coherencia ------------------------------------------

VARIABLES_EDITABLES = [
    "item_cnt_month_lag_1",
    "item_cnt_month_lag_2",
    "item_cnt_month_lag_3",
    "item_cnt_month_lag_6",
    "item_cnt_month_lag_12",
    "item_avg_cnt_lag_1",
    "shop_avg_cnt_lag_1",
    "shop_cat_avg_cnt_lag_1",
    "item_age",
    "item_price_last",
]


def reglas_edicion(base: dict) -> dict[str, dict[str, Any]]:
    """Indica qué variables de historial se pueden ajustar y en qué rango.

    Las reglas evitan combinaciones imposibles:
    - Un producto nuevo (sin ventas previas) no tiene lags, venta media ni
      precio: esas variables quedan fijas en "No disponible".
    - Si el producto nunca se vendió en la tienda, los lags del par quedan
      fijos (0 o "No disponible", según la cuadrícula).
    - La tienda siempre tuvo ventas el mes anterior (es requisito para
      elegirla), así que su venta media no puede ser "No disponible".
    - Un producto que ya se vendió tiene precio y antigüedad de al menos 1.

    Args:
        base: Variables calculadas con calcular_variables.

    Returns:
        Para cada variable editable: si es editable, si admite nulo y su
        rango (mínimo, máximo y paso).
    """
    tipicos = cargar_tipicos()
    producto_nuevo = base["item_is_new"] == 1
    par_nuevo = base["shop_item_is_new"] == 1
    reglas = {}
    for lag in cfg.LAGS:
        reglas[f"item_cnt_month_lag_{lag}"] = {
            "editable": not (producto_nuevo or par_nuevo),
            "nulo": True,
            "minimo": tipicos["lag"]["minimo"],
            "maximo": tipicos["lag"]["maximo"],
            "paso": 1.0,
            "mediana": tipicos["lag"]["mediana"],
        }
    for var, nulo, editable in [
        ("item_avg_cnt_lag_1", True, not producto_nuevo),
        ("shop_avg_cnt_lag_1", False, True),
        ("shop_cat_avg_cnt_lag_1", True, True),
        ("item_price_last", False, not producto_nuevo),
    ]:
        rango = tipicos[var]
        reglas[var] = {
            "editable": editable,
            "nulo": nulo,
            "minimo": rango["minimo"],
            "maximo": rango["maximo"],
            "paso": 0.01 if var == "item_price_last" else 0.0001,
            "mediana": rango["mediana"],
        }
    reglas["item_age"] = {
        "editable": not producto_nuevo,
        "nulo": False,
        "minimo": 1,
        "maximo": int(base["date_block_num"]),
        "paso": 1,
        "mediana": base["item_age"],
    }
    return reglas


def validar_coherencia(fila: dict, base: dict) -> list[str]:
    """Revisa que una fila no tenga combinaciones imposibles.

    Args:
        fila: Columnas que se enviarán al API (con ajustes manuales).
        base: Columnas calculadas desde el historial para el mismo par.

    Returns:
        Lista de mensajes en español; vacía si la fila es coherente.
    """
    errores = []
    mes = fila["date_block_num"]
    if fila["shop_id"] not in tiendas_validas(mes):
        errores.append(
            f"La tienda {fila['shop_id']} no tuvo ventas en "
            f"{nombre_mes(mes - 1)}, el mes anterior al que se predice."
        )
    if fila["item_id"] not in productos_validos(mes, fila["item_category_id"]):
        errores.append(
            f"El producto {fila['item_id']} no pertenece a la categoría "
            "elegida o aún no se había lanzado en el mes a predecir."
        )
    # Las columnas de catálogo y las banderas siempre salen del historial
    for col in [
        "month",
        "shop_city",
        "item_cat_type",
        "item_cat_subtype",
        "item_is_new",
        "shop_item_is_new",
    ]:
        if fila[col] != base[col]:
            errores.append(
                f"'{cfg.ETIQUETAS[col]}' no coincide con el historial del par."
            )

    reglas = reglas_edicion(base)
    for var, regla in reglas.items():
        valor = fila[var]
        if not regla["editable"] and valor != base[var]:
            errores.append(
                f"'{cfg.ETIQUETAS[var]}' no se puede ajustar para este par."
            )
        elif valor is None and not regla["nulo"] and base[var] is not None:
            errores.append(
                f"'{cfg.ETIQUETAS[var]}' no puede quedar como "
                f"{cfg.TEXTO_NULO}."
            )
        elif (
            valor is not None
            and regla["editable"]
            and not (regla["minimo"] <= valor <= regla["maximo"])
        ):
            errores.append(
                f"'{cfg.ETIQUETAS[var]}' debe estar entre "
                f"{regla['minimo']:g} y {regla['maximo']:g}."
            )

    lag_1 = fila["item_cnt_month_lag_1"]
    promedio = fila["item_avg_cnt_lag_1"]
    if (lag_1 is None) != (promedio is None):
        errores.append(
            "Las ventas del par hace 1 mes y la venta media del producto "
            "en el mes anterior deben estar ambas disponibles o ambas como "
            f"{cfg.TEXTO_NULO}: las dos dependen de si el producto se "
            "vendió en la cadena ese mes."
        )
    if lag_1 is not None and lag_1 > 0:
        if not promedio:
            errores.append(
                "Si el par vendió el mes anterior, la venta media del "
                "producto en ese mes debe ser mayor que 0."
            )
        if not fila["shop_cat_avg_cnt_lag_1"]:
            errores.append(
                "Si el par vendió el mes anterior, la venta media de la "
                "categoría en la tienda debe ser mayor que 0."
            )
    return errores


def a_json(fila: dict) -> dict:
    """Convierte los valores a tipos nativos de Python para el JSON.

    Los tipos de numpy o pandas (por ejemplo numpy.int64) no se pueden
    serializar; los NaN se envían como null.

    Args:
        fila: Columnas de un par.

    Returns:
        Diccionario con int, float, str o None, en el orden del API.
    """
    salida = {}
    for col in cfg.COLUMNAS_API:
        valor = fila[col]
        if valor is None or (isinstance(valor, float) and math.isnan(valor)):
            salida[col] = None
        elif isinstance(valor, str):
            salida[col] = valor
        elif col in ("item_cat_type", "item_cat_subtype", "shop_city"):
            salida[col] = str(valor)
        elif float(valor).is_integer() and not col.startswith(
            ("item_cnt", "item_avg", "shop_avg", "shop_cat", "item_price")
        ):
            salida[col] = int(valor)
        else:
            salida[col] = float(valor)
    return salida
