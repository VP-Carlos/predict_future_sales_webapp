# Web app de ventas - Predict Future Sales

Web app en **Streamlit** para el equipo de negocio de la cadena 1C Company.
Tiene dos secciones:

- **Dashboard:** analítica de las ventas históricas (enero 2013 a octubre
  2015) con filtros, KPIs, cinco gráficas y la tabla de datos. Funciona
  **sin el API**.
- **Predicción:** estima las ventas mensuales (`item_cnt_month`) de una o
  varias combinaciones tienda-producto. **Necesita el API corriendo**
  (repositorio `predict_future_sales_api`).

La web app **no carga el modelo**: todas las predicciones se piden al API por
HTTP/JSON.

## Estructura

```
predict_future_sales_webapp/
├── app.py                  # Entrada: configuración de página, menú y vista activa
├── .streamlit/config.toml  # Tema claro y oscuro
├── core/config.py          # Rutas, URL del API, menú, nombres en español, paletas
├── services/
│   ├── data.py             # Carga de datos (con caché), filtros, agregaciones y variables del modelo
│   └── api.py              # Cliente HTTP del API y manejo de errores
├── components/             # Menú, filtros, KPIs, gráficas, formularios y modales
├── views/
│   ├── dashboard.py        # Vista Dashboard
│   └── prediccion.py       # Vista Predicción
├── data/                   # Datos agregados (generados con scripts/generar_datos.py)
└── scripts/generar_datos.py
```

Regla de capas: `views/` arma la pantalla, `components/` dibuja piezas
reutilizables, `services/` obtiene datos (archivo o API) sin dibujar nada y
`core/` guarda la configuración.

## Instalación

Requiere **Python 3.12**.

```bash
cd predict_future_sales_webapp
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

Si `st.dataframe` falla con `Symbol not found ... protobuf`, reinstale
pyarrow con `pip install --force-reinstall --no-deps pyarrow`.

## Datos agregados

`sales_train.csv` pesa más de 100 MB y supera el límite de GitHub, por eso
**no se sube**. Los archivos de `data/` ya vienen generados en el
repositorio (unos 9 MB en total). Para regenerarlos se necesitan los CSV de
Kaggle (carpeta `data/raw` del repositorio de los proyectos #1 y #2):

```bash
python scripts/generar_datos.py --raw ../predict-future-sales/data/raw
```

El script aplica la misma limpieza del EDA (notebook 01), así que las cifras
coinciden con él (3,645,030 unidades netas):

1. Imputa el único precio negativo con la mediana del producto en el mes.
2. Elimina los 6 duplicados exactos.
3. Elimina las 3 transacciones extremas (precio > 100,000 o cantidad >= 1,000).
4. Unifica las tiendas duplicadas: 0 -> 57, 1 -> 58 y 11 -> 10.

| Archivo | Contenido | Tamaño |
|---|---|---|
| `ventas_par_mes.parquet` | Unidades netas e ingresos por mes, tienda y producto (1.6 millones de filas) | 8.1 MB |
| `precios_producto_mes.parquet` | Precio promedio de cada producto en cada mes | 0.8 MB |
| `productos.parquet` | Catálogo de productos con su categoría y primer mes de venta | 0.7 MB |
| `categorias.csv` | Catálogo de categorías con tipo y subtipo | 7 KB |
| `tiendas.csv` | Tiendas vigentes con su ciudad | 4 KB |
| `valores_tipicos.json` | Combinación típica y rangos observados para el formulario | 1 KB |

## Ejecución y conexión con el API

1. Levante el API (en otra terminal, desde su repositorio):

   ```bash
   cd predict_future_sales_api
   uvicorn app.main:app      # http://127.0.0.1:8000
   ```

2. Levante la web app:

   ```bash
   cd predict_future_sales_webapp
   streamlit run app.py      # http://localhost:8501
   ```

La URL del API se configura en `core/config.py` (`API_URL`) o con la
variable de entorno `SALES_API_URL` (por defecto `http://127.0.0.1:8000`):

```bash
# Linux / macOS
SALES_API_URL=http://otro-servidor:8000 streamlit run app.py
# Windows (PowerShell)
$env:SALES_API_URL = "http://otro-servidor:8000"; streamlit run app.py
```

## Dashboard

- **Filtros** en una fila: tienda y categoría (selección múltiple) y rango
  de meses.
- **KPIs:** unidades vendidas, ingresos, ventas mensuales promedio y tienda
  con más ventas. Con filtros activos, cada KPI muestra su variación
  porcentual contra el total.
- **Gráficas** (una por fila): evolución mensual (unidades e ingresos en dos
  paneles), ventas por tienda, ventas por categoría y productos más
  vendidos, heatmap tienda por mes y estacionalidad por mes del año (dos
  paneles, sin doble eje Y).
- **Tabla desplegable** con los datos filtrados.
- Las categorías se muestran en español; los nombres de tiendas y productos
  están en ruso en el dataset original y se muestran junto con su ID.

## Predicción

Formulario con las 20 variables que espera el API, agrupadas en secciones
plegables: mes a predecir, tienda y producto, historial de ventas y precio.

- **Una combinación:** sliders para las variables continuas, campo numérico
  con flechas para la antigüedad y listas desplegables con búsqueda para
  mes, tienda, categoría y producto (se muestra el nombre y se envía el ID).
  El botón **Predecir** llama a `/predict_one_row` y abre un modal con la
  predicción, la fecha y hora (dd/mm/aaaa - HH:mm:ss) y el UUID.
- **Varias combinaciones:** matriz con una fila por variable y una columna
  por par (Par 1, Par 2, ...). Las continuas usan campo numérico; un campo
  vacío significa "No disponible". Los botones **+** y **−** agregan un par
  típico o quitan el último (de 1 a 8). **Predecir n pares** llama a
  `/predict_multiple_rows` y muestra una tabla con par, predicción, fecha,
  UUID y error de cada fila.
- **Valores iniciales:** la combinación típica usa el valor más frecuente de
  las categóricas (tienda 31, categoría 40 "Cine - DVD" y su producto más
  vendido) y noviembre de 2015 (el mes de test).
- **Errores:** se distingue con un mensaje en español si el API no está
  corriendo (error de conexión), si tardó más de 15 segundos (timeout) o si
  rechazó los datos (422, con la causa que devuelve el API).

### Decisión: el historial se calcula automáticamente

El modelo usa 11 variables de historial (los lags 1, 2, 3, 6 y 12 del par,
las ventas medias del producto, de la tienda y de la categoría en la tienda
el mes anterior, el último precio, la antigüedad del producto y las banderas
de producto nuevo). Pedirlas a mano sería poco práctico y fácil de llenar con
valores imposibles, así que, siguiendo la sugerencia del enunciado, **la app
las calcula desde el histórico** según el mes, la tienda y el producto
elegidos (`services/data.py`, función `calcular_variables`).

El cálculo reproduce `build_feature_matrix` del proyecto #2: cuadrícula
mensual de tiendas activas por productos vendidos, objetivo recortado a
[0, 20] y cada variable del mes m calculada solo con meses anteriores a m.
Un lag es **No disponible** (null) si el par no estaba en la cuadrícula de
ese mes y **0** si estaba pero no vendió. Se verificó contra 960 filas
generadas con `build_feature_matrix` (sin ninguna diferencia) y las
predicciones de 460 pares de test coinciden con `submission.csv`.

El usuario ve siempre los valores calculados. Con **Ajustar manualmente**
puede modificarlos para simular otro escenario, solo donde tiene sentido:

- Producto sin ventas previas: lags, venta media y precio quedan fijos en
  No disponible.
- Producto que nunca se vendió en la tienda: los lags del par quedan fijos.
- La venta media de la tienda no puede quedar como No disponible (la tienda
  vendió el mes anterior, es requisito para elegirla) y el precio de un
  producto ya vendido tampoco.

### Validaciones de coherencia

Como el API no valida la coherencia entre columnas, la app evita las
combinaciones imposibles:

- Mes del año, ciudad, tipo y subtipo de categoría y banderas de producto
  nuevo se derivan del mes, la tienda, la categoría y el historial; no se
  editan.
- El producto se elige dentro de la categoría elegida, y solo aparecen
  productos ya lanzados en el mes (los nunca vendidos se tratan como
  nuevos).
- Solo aparecen tiendas con ventas en el mes anterior (se excluyen las
  cerradas o aún no abiertas); las tiendas duplicadas 0, 1 y 11 no
  aparecen porque se unificaron.
- Las ventas del par hace 1 mes y la venta media del producto en el mes
  anterior deben estar ambas disponibles o ambas No disponibles.
- Si el par vendió el mes anterior, la venta media del producto y la de la
  categoría en la tienda deben ser mayores que 0.
- Cada valor ajustado debe estar en el rango observado en los datos; la
  antigüedad de un producto ya vendido es de al menos 1 mes.

Si algo no es coherente, la app lo explica y deshabilita el botón de
predecir.

## Identidad visual

Paleta sobria con azul petróleo como color principal y ocre como acento,
con tema claro y oscuro en `.streamlit/config.toml` (se cambia desde el menú
de Streamlit: System, Light o Dark). Cada tema define su paleta de gráficas
(`chartCategoricalColors` y `chartSequentialColors`) y las gráficas de
Plotly la usan con `theme="streamlit"`.

Streamlit aplica esa paleta al dibujar las gráficas, pero no las vuelve a
dibujar cuando el usuario cambia de tema (limitación conocida, issue #11920
de Streamlit). Por eso `components/estilos.py` incluye un pequeño script que
detecta el cambio de tema y recarga la página: el tema elegido se conserva y
las gráficas quedan con la paleta correcta.
