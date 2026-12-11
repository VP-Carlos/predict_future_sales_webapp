"""Genera en data/ los archivos agregados y ligeros que usa la web app.

sales_train.csv pesa más de 100 MB y no se sube al repositorio. Este script
lo lee una sola vez, aplica la misma limpieza del EDA (notebook 01) y guarda
agregaciones mensuales con las que se arma el Dashboard y se calculan las
variables de historial (lags) que necesita el API.

Uso (desde la raíz de la web app):

    python scripts/generar_datos.py --raw ../predict-future-sales/data/raw
"""

import argparse
import json
from pathlib import Path

import pandas as pd

DIRECTORIO_DATOS = Path(__file__).resolve().parents[1] / "data"
RAW_POR_DEFECTO = (
    Path(__file__).resolve().parents[2]
    / "predict-future-sales"
    / "data"
    / "raw"
)

# Decisiones de limpieza del EDA (secciones 4.b, 4.c y 7.c)
MAPEO_TIENDAS = {0: 57, 1: 58, 11: 10}
PRECIO_MAXIMO = 100_000
CANTIDAD_MAXIMA = 1_000

# Recorte del objetivo mensual (igual que en el proyecto #2)
RANGO_OBJETIVO = (0, 20)
MES_TEST = 34

# Prefijos de shop_name que no son una ciudad (tiendas sin ubicación física)
PREFIJOS_SIN_CIUDAD = {"Выездная", "Интернет-магазин", "Цифровой"}


def leer_crudos(raw: Path) -> dict[str, pd.DataFrame]:
    """Lee los CSV de Kaggle.

    Args:
        raw: Carpeta con los archivos crudos.

    Returns:
        Diccionario con sales, items, item_categories y shops.
    """
    tipos_ventas = {
        "date_block_num": "int8",
        "shop_id": "int8",
        "item_id": "int16",
        "item_price": "float64",
        "item_cnt_day": "float32",
    }
    return {
        "sales": pd.read_csv(raw / "sales_train.csv", dtype=tipos_ventas),
        "items": pd.read_csv(raw / "items.csv"),
        "item_categories": pd.read_csv(raw / "item_categories.csv"),
        "shops": pd.read_csv(raw / "shops.csv"),
    }


def limpiar_ventas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Aplica la limpieza del EDA a sales_train.

    1. Imputa los precios <= 0 con la mediana del producto en el mes.
    2. Elimina los duplicados exactos (conserva la primera aparición).
    3. Elimina las transacciones con precio > 100,000 o cantidad >= 1,000.
    4. Unifica las tiendas duplicadas (0 -> 57, 1 -> 58, 11 -> 10).

    Args:
        ventas: Tabla sales_train cruda.

    Returns:
        Ventas limpias, sin la columna date.
    """
    ventas = ventas.copy()
    invalidos = ventas["item_price"] <= 0
    if invalidos.any():
        mediana = (
            ventas[~invalidos]
            .groupby(["item_id", "date_block_num"])["item_price"]
            .median()
        )
        llaves = pd.MultiIndex.from_frame(
            ventas.loc[invalidos, ["item_id", "date_block_num"]]
        )
        ventas.loc[invalidos, "item_price"] = mediana.reindex(
            llaves
        ).to_numpy()

    ventas = ventas.drop_duplicates(keep="first")
    extremos = (ventas["item_price"] > PRECIO_MAXIMO) | (
        ventas["item_cnt_day"] >= CANTIDAD_MAXIMA
    )
    ventas = ventas[~extremos]
    ventas["shop_id"] = ventas["shop_id"].replace(MAPEO_TIENDAS)
    return ventas.drop(columns="date").reset_index(drop=True)


def catalogo_tiendas(shops: pd.DataFrame) -> pd.DataFrame:
    """Tiendas vigentes con su ciudad (primera palabra del nombre).

    Args:
        shops: Catálogo shops.csv.

    Returns:
        Tiendas sin los IDs unificados, con shop_city vacía en las tiendas
        sin ubicación física.
    """
    tiendas = shops[~shops["shop_id"].isin(MAPEO_TIENDAS)].copy()
    primera = (
        tiendas["shop_name"]
        .str.split(" ")
        .str[0]
        .str.replace("!", "", regex=False)
    )
    tiendas["shop_city"] = primera.where(~primera.isin(PREFIJOS_SIN_CIUDAD))
    return tiendas[["shop_id", "shop_name", "shop_city"]]


def catalogo_categorias(item_categories: pd.DataFrame) -> pd.DataFrame:
    """Categorías con su tipo y subtipo, igual que en features.py.

    Args:
        item_categories: Catálogo item_categories.csv.

    Returns:
        Categorías con item_cat_type e item_cat_subtype.
    """
    nombre = item_categories["item_category_name"]
    partes = nombre.str.split(" - ", n=1)
    categorias = item_categories.copy()
    categorias["item_cat_type"] = (
        partes.str[0].str.replace(r"\s*\(.*\)$", "", regex=True).str.strip()
    )
    categorias["item_cat_subtype"] = partes.str[1].str.strip()
    return categorias


def agregar_par_mes(ventas: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """Ventas netas e ingresos por mes, tienda y producto.

    Args:
        ventas: Ventas limpias.
        items: Catálogo items.csv.

    Returns:
        Una fila por mes-tienda-producto con unidades e ingresos.
    """
    ventas = ventas.assign(
        ingresos=ventas["item_price"] * ventas["item_cnt_day"]
    )
    par_mes = (
        ventas.groupby(["date_block_num", "shop_id", "item_id"])
        .agg(unidades=("item_cnt_day", "sum"), ingresos=("ingresos", "sum"))
        .reset_index()
    )
    categoria = items.set_index("item_id")["item_category_id"]
    par_mes["item_category_id"] = (
        par_mes["item_id"].map(categoria).astype("int8")
    )
    par_mes["unidades"] = par_mes["unidades"].astype("float32")
    return par_mes


def agregar_producto_mes(ventas: pd.DataFrame) -> pd.DataFrame:
    """Precio promedio de cada producto en cada mes.

    Igual que en features.py: promedio simple de item_price sobre las
    transacciones del mes, calculado en float32.

    Args:
        ventas: Ventas limpias.

    Returns:
        Una fila por producto-mes con precio_medio.
    """
    precios = ventas.assign(item_price=ventas["item_price"].astype("float32"))
    return (
        precios.groupby(["item_id", "date_block_num"])["item_price"]
        .mean()
        .astype("float32")
        .rename("precio_medio")
        .reset_index()
    )


def valores_tipicos(
    ventas: pd.DataFrame, par_mes: pd.DataFrame, producto_mes: pd.DataFrame
) -> dict:
    """Combinación típica y rangos observados para el formulario.

    Args:
        ventas: Ventas limpias.
        par_mes: Ventas por mes, tienda y producto.
        producto_mes: Precio promedio por producto y mes.

    Returns:
        Moda de las categóricas, mediana y rango de las continuas.
    """
    ventas = ventas.merge(
        par_mes[["item_id", "item_category_id"]].drop_duplicates(),
        on="item_id",
    )
    tienda = int(ventas["shop_id"].mode()[0])
    categoria = int(ventas["item_category_id"].mode()[0])
    producto = int(
        ventas.loc[ventas["item_category_id"] == categoria, "item_id"].mode()[
            0
        ]
    )

    # Promedios mensuales recortados, como los lags agregados de features.py
    recortado = par_mes.assign(u=par_mes["unidades"].clip(*RANGO_OBJETIVO))
    n_tiendas = recortado.groupby("date_block_num")["shop_id"].nunique()
    n_items = recortado.groupby("date_block_num")["item_id"].nunique()
    n_items_cat = recortado.groupby(["date_block_num", "item_category_id"])[
        "item_id"
    ].nunique()
    prom_item = recortado.groupby(["date_block_num", "item_id"])["u"].sum()
    prom_item = (
        prom_item
        / n_tiendas.reindex(prom_item.index.get_level_values(0)).to_numpy()
    )
    prom_tienda = recortado.groupby(["date_block_num", "shop_id"])["u"].sum()
    prom_tienda = (
        prom_tienda
        / n_items.reindex(prom_tienda.index.get_level_values(0)).to_numpy()
    )
    prom_cat = recortado.groupby(
        ["date_block_num", "shop_id", "item_category_id"]
    )["u"].sum()
    llaves = pd.MultiIndex.from_arrays(
        [
            prom_cat.index.get_level_values(0),
            prom_cat.index.get_level_values(2),
        ]
    )
    prom_cat = prom_cat / n_items_cat.reindex(llaves).to_numpy()

    def resumen(serie: pd.Series) -> dict:
        ultimo = serie[serie.index.get_level_values(0) == MES_TEST - 1]
        return {
            "mediana": round(float(ultimo.median()), 4),
            "minimo": round(float(serie.min()), 4),
            "maximo": round(float(serie.max()), 4),
        }

    precios = producto_mes.set_index(["date_block_num", "item_id"])
    return {
        "tienda": tienda,
        "categoria": categoria,
        "producto": producto,
        "mes": MES_TEST,
        "lag": {
            "mediana": float(
                recortado.loc[
                    recortado["date_block_num"] == MES_TEST - 1, "u"
                ].median()
            ),
            "minimo": float(RANGO_OBJETIVO[0]),
            "maximo": float(RANGO_OBJETIVO[1]),
        },
        "item_avg_cnt_lag_1": resumen(prom_item),
        "shop_avg_cnt_lag_1": resumen(prom_tienda),
        "shop_cat_avg_cnt_lag_1": resumen(prom_cat),
        "item_price_last": resumen(precios["precio_medio"]),
    }


def main() -> None:
    """Lee los datos crudos, los limpia y guarda las agregaciones."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--raw",
        type=Path,
        default=RAW_POR_DEFECTO,
        help="Carpeta con los CSV de Kaggle (data/raw del proyecto #1)",
    )
    args = parser.parse_args()

    crudos = leer_crudos(args.raw)
    ventas = limpiar_ventas(crudos["sales"])
    par_mes = agregar_par_mes(ventas, crudos["items"])
    producto_mes = agregar_producto_mes(ventas)

    primer_mes = ventas.groupby("item_id")["date_block_num"].min()
    productos = crudos["items"][["item_id", "item_name", "item_category_id"]]
    productos = productos.assign(
        primer_mes=productos["item_id"].map(primer_mes).astype("Int8")
    )

    DIRECTORIO_DATOS.mkdir(exist_ok=True)
    catalogo_tiendas(crudos["shops"]).to_csv(
        DIRECTORIO_DATOS / "tiendas.csv", index=False
    )
    catalogo_categorias(crudos["item_categories"]).to_csv(
        DIRECTORIO_DATOS / "categorias.csv", index=False
    )
    productos.to_parquet(DIRECTORIO_DATOS / "productos.parquet", index=False)
    par_mes.to_parquet(
        DIRECTORIO_DATOS / "ventas_par_mes.parquet", index=False
    )
    producto_mes.to_parquet(
        DIRECTORIO_DATOS / "precios_producto_mes.parquet", index=False
    )
    tipicos = valores_tipicos(ventas, par_mes, producto_mes)
    (DIRECTORIO_DATOS / "valores_tipicos.json").write_text(
        json.dumps(tipicos, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    print(f"Transacciones limpias: {len(ventas):,}")
    print(f"Unidades netas: {ventas['item_cnt_day'].sum():,.0f}")
    ingresos = (ventas["item_price"] * ventas["item_cnt_day"]).sum()
    print(f"Ingresos: {ingresos:,.2f}")
    for archivo in sorted(DIRECTORIO_DATOS.iterdir()):
        print(f"{archivo.name:<30} {archivo.stat().st_size / 1e6:8.2f} MB")
    print("Valores típicos:", tipicos)


if __name__ == "__main__":
    main()
