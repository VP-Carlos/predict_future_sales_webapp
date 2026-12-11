"""Configuración de la web app: rutas, API, menú y nombres en español.

La paleta de colores de cada tema está en .streamlit/config.toml.
"""

import os
from pathlib import Path

# --- Rutas de datos ---------------------------------------------------------

DIRECTORIO_BASE = Path(__file__).resolve().parents[1]
DIRECTORIO_DATOS = DIRECTORIO_BASE / "data"
RUTA_VENTAS = DIRECTORIO_DATOS / "ventas_par_mes.parquet"
RUTA_PRECIOS = DIRECTORIO_DATOS / "precios_producto_mes.parquet"
RUTA_PRODUCTOS = DIRECTORIO_DATOS / "productos.parquet"
RUTA_TIENDAS = DIRECTORIO_DATOS / "tiendas.csv"
RUTA_CATEGORIAS = DIRECTORIO_DATOS / "categorias.csv"
RUTA_TIPICOS = DIRECTORIO_DATOS / "valores_tipicos.json"

# --- API de predicción ------------------------------------------------------

API_URL = os.getenv("SALES_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIEMPO_ESPERA_API = 15  # segundos
MAX_PARES = 8

# --- Menú lateral -----------------------------------------------------------

MENU = [
    {
        "clave": "dashboard",
        "icono": ":material/bar_chart:",
        "nombre": "Dashboard",
        "descripcion": "Analítica de las ventas históricas",
    },
    {
        "clave": "prediccion",
        "icono": ":material/online_prediction:",
        "nombre": "Predicción",
        "descripcion": "Estimación con el API, una o varias combinaciones "
        "tienda-producto",
    },
]

# --- Calendario -------------------------------------------------------------

ANIO_INICIAL = 2013  # date_block_num 0 = enero de 2013
ULTIMO_MES_HISTORICO = 33  # octubre de 2015
MES_TEST = 34  # noviembre de 2015, el mes de test.csv
PRIMER_MES_PREDICCION = 12  # primer mes con lag de 12 meses
MESES_ES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]
MESES_CORTOS = [m[:3] for m in MESES_ES]

# --- Variables del modelo ---------------------------------------------------

LAGS = [1, 2, 3, 6, 12]
RANGO_OBJETIVO = (0.0, 20.0)
TIENDAS_UNIFICADAS = {0: 57, 1: 58, 11: 10}  # decisión del EDA (4.c)
CODIGO_NULO = "NA"  # opción "No disponible" en listas
TEXTO_NULO = "No disponible"

# Columnas que espera el API, en el orden del pipeline
COLUMNAS_API = [
    "date_block_num",
    "shop_id",
    "item_id",
    "month",
    "item_category_id",
    "shop_city",
    "item_cat_type",
    "item_cat_subtype",
    "item_cnt_month_lag_1",
    "item_cnt_month_lag_2",
    "item_cnt_month_lag_3",
    "item_cnt_month_lag_6",
    "item_cnt_month_lag_12",
    "item_avg_cnt_lag_1",
    "shop_avg_cnt_lag_1",
    "shop_cat_avg_cnt_lag_1",
    "item_price_last",
    "item_age",
    "item_is_new",
    "shop_item_is_new",
]

ETIQUETAS = {
    "date_block_num": "Mes a predecir",
    "month": "Mes del año",
    "shop_id": "Tienda",
    "shop_city": "Ciudad de la tienda",
    "item_category_id": "Categoría",
    "item_cat_type": "Tipo de categoría",
    "item_cat_subtype": "Subtipo de categoría",
    "item_id": "Producto",
    "item_cnt_month_lag_1": "Ventas del par hace 1 mes",
    "item_cnt_month_lag_2": "Ventas del par hace 2 meses",
    "item_cnt_month_lag_3": "Ventas del par hace 3 meses",
    "item_cnt_month_lag_6": "Ventas del par hace 6 meses",
    "item_cnt_month_lag_12": "Ventas del par hace 12 meses",
    "item_avg_cnt_lag_1": "Venta media del producto por tienda (mes anterior)",
    "shop_avg_cnt_lag_1": "Venta media por producto de la tienda (mes "
    "anterior)",
    "shop_cat_avg_cnt_lag_1": "Venta media por producto de la categoría en "
    "la tienda (mes anterior)",
    "item_price_last": "Último precio conocido (rublos)",
    "item_age": "Antigüedad del producto (meses)",
    "item_is_new": "Producto nuevo (sin ventas previas)",
    "shop_item_is_new": "Producto nuevo en la tienda",
}

# Secciones plegables del formulario y variables de cada una
SECCIONES = [
    ("Mes a predecir", ["date_block_num", "month"]),
    (
        "Tienda y producto",
        [
            "shop_id",
            "shop_city",
            "item_category_id",
            "item_cat_type",
            "item_cat_subtype",
            "item_id",
        ],
    ),
    (
        "Historial de ventas",
        [
            "item_cnt_month_lag_1",
            "item_cnt_month_lag_2",
            "item_cnt_month_lag_3",
            "item_cnt_month_lag_6",
            "item_cnt_month_lag_12",
            "item_avg_cnt_lag_1",
            "shop_avg_cnt_lag_1",
            "shop_cat_avg_cnt_lag_1",
            "item_age",
            "item_is_new",
            "shop_item_is_new",
        ],
    ),
    ("Precio", ["item_price_last"]),
]

# --- Nombres en español -----------------------------------------------------

COLUMNAS_ES = {
    "date_block_num": "Mes (índice)",
    "fecha": "Mes",
    "shop_id": "ID tienda",
    "tienda": "Tienda",
    "item_category_id": "ID categoría",
    "categoria": "Categoría",
    "item_id": "ID producto",
    "producto": "Producto",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (rublos)",
}

# Traducción de las 84 categorías. Se mantiene el formato "Tipo - Subtipo"
# del nombre original para poder derivar el tipo y el subtipo en español.
CATEGORIAS_ES = {
    0: "PC - Audífonos y diademas",
    1: "Accesorios - PS2",
    2: "Accesorios - PS3",
    3: "Accesorios - PS4",
    4: "Accesorios - PSP",
    5: "Accesorios - PSVita",
    6: "Accesorios - Xbox 360",
    7: "Accesorios - Xbox One",
    8: "Boletos (digital)",
    9: "Entrega de productos",
    10: "Consolas - PS2",
    11: "Consolas - PS3",
    12: "Consolas - PS4",
    13: "Consolas - PSP",
    14: "Consolas - PSVita",
    15: "Consolas - Xbox 360",
    16: "Consolas - Xbox One",
    17: "Consolas - Otras",
    18: "Juegos - PS2",
    19: "Juegos - PS3",
    20: "Juegos - PS4",
    21: "Juegos - PSP",
    22: "Juegos - PSVita",
    23: "Juegos - Xbox 360",
    24: "Juegos - Xbox One",
    25: "Juegos - Accesorios para juegos",
    26: "Juegos Android - Digital",
    27: "Juegos MAC - Digital",
    28: "Juegos PC - Ediciones adicionales",
    29: "Juegos PC - Ediciones de colección",
    30: "Juegos PC - Ediciones estándar",
    31: "Juegos PC - Digital",
    32: "Tarjetas de pago (cine, música, juegos)",
    33: "Tarjetas de pago - Live!",
    34: "Tarjetas de pago - Live! (digital)",
    35: "Tarjetas de pago - PSN",
    36: "Tarjetas de pago - Windows (digital)",
    37: "Cine - Blu-Ray",
    38: "Cine - Blu-Ray 3D",
    39: "Cine - Blu-Ray 4K",
    40: "Cine - DVD",
    41: "Cine - Coleccionables",
    42: "Libros - Artbooks y enciclopedias",
    43: "Libros - Audiolibros",
    44: "Libros - Audiolibros (digital)",
    45: "Libros - Audiolibros 1C",
    46: "Libros - Negocios",
    47: "Libros - Cómics y manga",
    48: "Libros - Computación",
    49: "Libros - Material didáctico 1C",
    50: "Libros - Postales",
    51: "Libros - Divulgación",
    52: "Libros - Guías de viaje",
    53: "Libros - Ficción",
    54: "Libros - Digital",
    55: "Música - CD de producción local",
    56: "Música - CD de marca",
    57: "Música - MP3",
    58: "Música - Vinilo",
    59: "Música - Videos musicales",
    60: "Música - Ediciones de regalo",
    61: "Regalos - Artículos promocionales",
    62: "Regalos - Gadgets, robots y deporte",
    63: "Regalos - Peluches",
    64: "Regalos - Juegos de mesa",
    65: "Regalos - Juegos de mesa (compactos)",
    66: "Regalos - Postales y calcomanías",
    67: "Regalos - Didácticos",
    68: "Regalos - Certificados y servicios",
    69: "Regalos - Recuerdos",
    70: "Regalos - Recuerdos (colgantes)",
    71: "Regalos - Bolsas, álbumes y tapetes de ratón",
    72: "Regalos - Figuras",
    73: "Programas - 1C:Enterprise 8",
    74: "Programas - MAC (digital)",
    75: "Programas - Hogar y oficina",
    76: "Programas - Hogar y oficina (digital)",
    77: "Programas - Educativos",
    78: "Programas - Educativos (digital)",
    79: "Servicios",
    80: "Servicios - Boletos",
    81: "Medios vírgenes (a granel)",
    82: "Medios vírgenes (por unidad)",
    83: "Baterías",
}
