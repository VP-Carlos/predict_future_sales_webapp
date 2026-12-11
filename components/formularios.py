"""Formularios de predicción: un par (con sliders) y matriz de varios pares.

Las variables de historial se calculan automáticamente desde el histórico
según el mes, la tienda y el producto elegidos. El usuario puede revisarlas
y, si activa "Ajustar manualmente", modificar las que tienen sentido para
ese par (services.data.reglas_edicion decide cuáles y en qué rango).
"""

from collections.abc import Callable
from typing import Any

import streamlit as st

from core import config as cfg
from services import data

VARIABLES_LAG = [f"item_cnt_month_lag_{lag}" for lag in cfg.LAGS]
VARIABLES_PROMEDIO = [
    "item_avg_cnt_lag_1",
    "shop_avg_cnt_lag_1",
    "shop_cat_avg_cnt_lag_1",
]
PREFIJO_UNO = "u"


def _clave(prefijo: str, campo: str) -> str:
    """Arma la clave de session_state de un campo de un par.

    Args:
        prefijo: Identificador del par ("u" o "m0", "m1", ...).
        campo: Nombre del campo.

    Returns:
        Clave única, por ejemplo "m2_shop_id".
    """
    return f"{prefijo}_{campo}"


def inicializar_par(prefijo: str) -> None:
    """Asigna la combinación típica a un par que aún no tiene valores.

    La combinación típica usa el valor más frecuente de las categóricas
    (tienda, categoría y producto) y el mes de test (noviembre de 2015).

    Args:
        prefijo: Identificador del par.
    """
    tipicos = data.cargar_tipicos()
    for campo, valor in [
        ("date_block_num", tipicos["mes"]),
        ("shop_id", tipicos["tienda"]),
        ("item_category_id", tipicos["categoria"]),
        ("item_id", tipicos["producto"]),
        ("ajustar", False),
    ]:
        st.session_state.setdefault(_clave(prefijo, campo), valor)


def _asegurar_opcion(clave: str, opciones: list[int], preferida: int) -> None:
    """Corrige el valor guardado si ya no es una opción válida.

    Por ejemplo, al cambiar el mes, la tienda elegida puede dejar de ser
    válida (cerrada o aún no abierta).

    Args:
        clave: Clave del selectbox en session_state.
        opciones: Opciones válidas.
        preferida: Opción que se usa si es válida (la típica).
    """
    if st.session_state.get(clave) not in opciones:
        st.session_state[clave] = (
            preferida if preferida in opciones else opciones[0]
        )


def _visibilidad(compacto: bool) -> str:
    """Oculta la etiqueta del control en la matriz (va en la 1a columna)."""
    return "collapsed" if compacto else "visible"


def _derivado(etiqueta: str, texto: str, clave: str, compacto: bool) -> None:
    """Muestra un valor que se deriva de otros campos y no se edita.

    Args:
        etiqueta: Nombre del campo.
        texto: Valor que se muestra.
        clave: Clave del control.
        compacto: True en la matriz de varios pares.
    """
    st.session_state[clave] = texto
    st.text_input(
        etiqueta,
        key=clave,
        disabled=True,
        label_visibility=_visibilidad(compacto),
    )


# --- Selectores de mes, tienda, categoría y producto -------------------------


def selector_mes(prefijo: str, compacto: bool) -> int:
    """Lista desplegable del mes a predecir.

    Args:
        prefijo: Identificador del par.
        compacto: True en la matriz de varios pares.

    Returns:
        Mes elegido (date_block_num).
    """
    return st.selectbox(
        cfg.ETIQUETAS["date_block_num"],
        options=data.meses_prediccion(),
        format_func=lambda m: (
            f"{data.nombre_mes(m, corto=compacto)} (mes {m})"
        ),
        key=_clave(prefijo, "date_block_num"),
        label_visibility=_visibilidad(compacto),
        help="Del mes 12 (enero 2014) al 34 (noviembre 2015, el mes de "
        "test). Los meses históricos sirven para comparar con lo vendido.",
    )


def selector_tienda(prefijo: str, mes: int, compacto: bool) -> int:
    """Lista desplegable con búsqueda de las tiendas válidas para el mes.

    Args:
        prefijo: Identificador del par.
        mes: Mes a predecir.
        compacto: True en la matriz de varios pares.

    Returns:
        ID de la tienda elegida.
    """
    tiendas = data.cargar_tiendas()
    opciones = data.tiendas_validas(mes)
    clave = _clave(prefijo, "shop_id")
    _asegurar_opcion(clave, opciones, data.cargar_tipicos()["tienda"])
    return st.selectbox(
        cfg.ETIQUETAS["shop_id"],
        options=opciones,
        format_func=lambda t: tiendas.at[t, "etiqueta"],
        key=clave,
        label_visibility=_visibilidad(compacto),
        help="Solo tiendas con ventas en el mes anterior. Las tiendas 0, 1 "
        "y 11 se unificaron con la 57, 58 y 10.",
    )


def selector_categoria(prefijo: str, mes: int, compacto: bool) -> int:
    """Lista desplegable con búsqueda de las categorías de producto.

    Args:
        prefijo: Identificador del par.
        mes: Mes a predecir.
        compacto: True en la matriz de varios pares.

    Returns:
        ID de la categoría elegida.
    """
    categorias = data.cargar_categorias()
    opciones = data.categorias_validas(mes)
    clave = _clave(prefijo, "item_category_id")
    _asegurar_opcion(clave, opciones, data.cargar_tipicos()["categoria"])
    return st.selectbox(
        cfg.ETIQUETAS["item_category_id"],
        options=opciones,
        format_func=lambda c: categorias.at[c, "etiqueta"],
        key=clave,
        label_visibility=_visibilidad(compacto),
    )


def selector_producto(
    prefijo: str, mes: int, categoria: int, compacto: bool
) -> int:
    """Lista desplegable con búsqueda de los productos de la categoría.

    Args:
        prefijo: Identificador del par.
        mes: Mes a predecir.
        categoria: Categoría elegida.
        compacto: True en la matriz de varios pares.

    Returns:
        ID del producto elegido.
    """
    productos = data.cargar_productos()
    opciones = data.productos_validos(mes, categoria)
    clave = _clave(prefijo, "item_id")
    _asegurar_opcion(clave, opciones, data.cargar_tipicos()["producto"])
    return st.selectbox(
        cfg.ETIQUETAS["item_id"],
        options=opciones,
        format_func=lambda i: productos.at[i, "etiqueta"],
        key=clave,
        label_visibility=_visibilidad(compacto),
        help="Productos de la categoría elegida ya lanzados en el mes. "
        "Los productos sin ventas previas se tratan como nuevos.",
    )


def _texto_ciudad(tienda: int) -> str:
    """Ciudad de la tienda, o 'No disponible' si no tiene ubicación."""
    ciudad = data.cargar_tiendas().at[tienda, "shop_city"]
    return ciudad or f"{cfg.TEXTO_NULO} (sin ubicación física)"


def _texto_tipo(categoria: int, campo: str) -> str:
    """Tipo o subtipo en español de una categoría.

    Args:
        categoria: ID de la categoría.
        campo: "tipo_es" o "subtipo_es".

    Returns:
        Texto en español, o 'No disponible' si no existe.
    """
    return data.cargar_categorias().at[categoria, campo] or cfg.TEXTO_NULO


def _texto_si_no(valor: int) -> str:
    """Convierte una bandera 0/1 en 'No'/'Sí'."""
    return "Sí" if valor == 1 else "No"


# --- Controles del historial -------------------------------------------------


def _escribir(
    prefijo: str, var: str, valor: Any, regla: dict, compacto: bool
) -> None:
    """Guarda en session_state el valor de un control de historial.

    Args:
        prefijo: Identificador del par.
        var: Variable del modelo.
        valor: Valor que debe mostrar el control (None = No disponible).
        regla: Regla de edición de la variable.
        compacto: True en la matriz (campos numéricos).
    """
    clave = _clave(prefijo, var)
    if var == "item_age":
        st.session_state[clave] = int(valor)
    elif compacto:
        st.session_state[clave] = None if valor is None else float(valor)
    elif var in VARIABLES_LAG:
        st.session_state[clave] = (
            cfg.CODIGO_NULO if valor is None else int(valor)
        )
    else:
        st.session_state[f"{clave}_na"] = valor is None
        st.session_state[clave] = float(
            regla["mediana"] if valor is None else valor
        )


def _leer(prefijo: str, var: str, compacto: bool) -> Any:
    """Lee el valor de un control de historial.

    Args:
        prefijo: Identificador del par.
        var: Variable del modelo.
        compacto: True en la matriz (campos numéricos).

    Returns:
        Valor numérico, o None si se marcó "No disponible".
    """
    clave = _clave(prefijo, var)
    valor = st.session_state[clave]
    if var == "item_age":
        return int(valor)
    if compacto:
        return None if valor is None else float(valor)
    if var in VARIABLES_LAG:
        return None if valor == cfg.CODIGO_NULO else float(valor)
    return None if st.session_state[f"{clave}_na"] else float(valor)


def _sincronizar(
    prefijo: str, base: dict, reglas: dict, ajustar: bool, compacto: bool
) -> None:
    """Pone en los controles los valores calculados desde el historial.

    Se hace siempre que el ajuste manual está apagado o cambió el par
    (mes, tienda o producto). Las variables que no se pueden ajustar
    siempre muestran el valor calculado.

    Args:
        prefijo: Identificador del par.
        base: Variables calculadas con services.data.calcular_variables.
        reglas: Reglas de edición del par.
        ajustar: Si el ajuste manual está activo.
        compacto: True en la matriz.
    """
    firma = (base["date_block_num"], base["shop_id"], base["item_id"])
    clave_firma = _clave(prefijo, "firma")
    cambio = st.session_state.get(clave_firma) != firma
    for var in data.VARIABLES_EDITABLES:
        if cambio or not ajustar or not reglas[var]["editable"]:
            _escribir(prefijo, var, base[var], reglas[var], compacto)
    st.session_state[clave_firma] = firma


def _formato(var: str) -> str:
    """Formato numérico del control según la variable."""
    if var in VARIABLES_LAG or var == "item_age":
        return "%d" if var == "item_age" else "%.0f"
    return "%.2f" if var == "item_price_last" else "%.4f"


def _control(
    prefijo: str, var: str, regla: dict, habilitado: bool, compacto: bool
) -> None:
    """Dibuja el control de una variable de historial o precio.

    Un par: las continuas usan slider con el rango observado (con la opción
    "No disponible" cuando el dato puede no existir) y la antigüedad usa un
    campo numérico con flechas. Matriz: todas usan campo numérico; un
    campo vacío significa "No disponible".

    Args:
        prefijo: Identificador del par.
        var: Variable del modelo.
        regla: Regla de edición de la variable.
        habilitado: Si el usuario puede modificarla.
        compacto: True en la matriz.
    """
    clave = _clave(prefijo, var)
    etiqueta = cfg.ETIQUETAS[var]
    visible = _visibilidad(compacto)
    if var == "item_age":
        st.number_input(
            etiqueta,
            min_value=0,
            max_value=cfg.MES_TEST,
            step=1,
            key=clave,
            disabled=not habilitado,
            label_visibility=visible,
        )
    elif compacto:
        # value=None permite vaciar el campo (No disponible); el valor
        # inicial viene de session_state (ver _escribir).
        st.number_input(
            etiqueta,
            value=None,
            min_value=float(regla["minimo"]),
            max_value=float(regla["maximo"]),
            step=float(regla["paso"]),
            format=_formato(var),
            key=clave,
            disabled=not habilitado,
            placeholder=cfg.TEXTO_NULO,
            label_visibility=visible,
        )
    elif var in VARIABLES_LAG:
        st.select_slider(
            etiqueta,
            options=[cfg.CODIGO_NULO]
            + list(range(int(regla["minimo"]), int(regla["maximo"]) + 1)),
            format_func=lambda o: (
                cfg.TEXTO_NULO if o == cfg.CODIGO_NULO else str(o)
            ),
            key=clave,
            disabled=not habilitado,
        )
    else:
        col_slider, col_nulo = st.columns(
            [3, 1.3], vertical_alignment="bottom"
        )
        with col_nulo:
            st.checkbox(
                cfg.TEXTO_NULO,
                key=f"{clave}_na",
                disabled=not (habilitado and regla["nulo"]),
            )
        with col_slider:
            st.slider(
                etiqueta,
                min_value=float(regla["minimo"]),
                max_value=float(regla["maximo"]),
                step=float(regla["paso"]),
                format=_formato(var),
                key=clave,
                disabled=not habilitado or st.session_state[f"{clave}_na"],
            )


def _aplicar_ajustes(
    prefijo: str, base: dict, reglas: dict, ajustar: bool, compacto: bool
) -> dict:
    """Arma la fila final: valores calculados más los ajustes manuales.

    Args:
        prefijo: Identificador del par.
        base: Variables calculadas desde el historial.
        reglas: Reglas de edición del par.
        ajustar: Si el ajuste manual está activo.
        compacto: True en la matriz.

    Returns:
        Fila con las 20 columnas que se envían al API.
    """
    fila = dict(base)
    if ajustar:
        for var in data.VARIABLES_EDITABLES:
            if reglas[var]["editable"]:
                fila[var] = _leer(prefijo, var, compacto)
    return fila


def _avisos_par(base: dict) -> list[str]:
    """Explica por qué algunas variables quedan fijas para el par.

    Args:
        base: Variables calculadas desde el historial.

    Returns:
        Mensajes informativos.
    """
    if base["item_is_new"] == 1:
        return [
            "Producto sin ventas antes de este mes: no tiene historial ni "
            "precio, así que esas variables quedan como No disponible."
        ]
    if base["shop_item_is_new"] == 1:
        return [
            "El producto nunca se vendió en esta tienda: las ventas del "
            "par en meses anteriores quedan fijas."
        ]
    return []


# --- Formulario de un par ----------------------------------------------------


def formulario_un_par() -> tuple[dict, dict]:
    """Dibuja el formulario de una combinación tienda-producto.

    Returns:
        La fila que se enviará al API y la fila calculada desde el
        historial (para validar la coherencia).
    """
    p = PREFIJO_UNO
    inicializar_par(p)

    with st.expander("Mes a predecir", expanded=True):
        col_mes, col_mes_anio = st.columns(2)
        with col_mes:
            mes = selector_mes(p, False)
        with col_mes_anio:
            _derivado(
                cfg.ETIQUETAS["month"],
                cfg.MESES_ES[mes % 12],
                _clave(p, "month"),
                False,
            )

    with st.expander("Tienda y producto", expanded=True):
        col_tienda, col_ciudad = st.columns([2, 1])
        with col_tienda:
            tienda = selector_tienda(p, mes, False)
        with col_ciudad:
            _derivado(
                cfg.ETIQUETAS["shop_city"],
                _texto_ciudad(tienda),
                _clave(p, "shop_city"),
                False,
            )
        col_cat, col_tipo, col_subtipo = st.columns([2, 1, 1])
        with col_cat:
            categoria = selector_categoria(p, mes, False)
        with col_tipo:
            _derivado(
                cfg.ETIQUETAS["item_cat_type"],
                _texto_tipo(categoria, "tipo_es"),
                _clave(p, "item_cat_type"),
                False,
            )
        with col_subtipo:
            _derivado(
                cfg.ETIQUETAS["item_cat_subtype"],
                _texto_tipo(categoria, "subtipo_es"),
                _clave(p, "item_cat_subtype"),
                False,
            )
        producto = selector_producto(p, mes, categoria, False)

    base = data.calcular_variables(mes, tienda, producto)
    reglas = data.reglas_edicion(base)

    with st.expander("Historial de ventas", expanded=True):
        st.caption(
            "Se calcula automáticamente con las ventas hasta "
            f"{data.nombre_mes(mes - 1)}, con la misma lógica del modelo. "
            "Active el ajuste manual para simular otro escenario."
        )
        ajustar = st.toggle("Ajustar manualmente", key=_clave(p, "ajustar"))
        _sincronizar(p, base, reglas, ajustar, False)
        for aviso in _avisos_par(base):
            st.info(aviso, icon=":material/info:")
        columnas = st.columns(2)
        for i, var in enumerate(VARIABLES_LAG + VARIABLES_PROMEDIO):
            with columnas[i % 2]:
                _control(
                    p,
                    var,
                    reglas[var],
                    ajustar and reglas[var]["editable"],
                    False,
                )
        col_edad, col_nuevo, col_nuevo_tienda = st.columns(3)
        with col_edad:
            _control(
                p,
                "item_age",
                reglas["item_age"],
                ajustar and reglas["item_age"]["editable"],
                False,
            )
        with col_nuevo:
            _derivado(
                cfg.ETIQUETAS["item_is_new"],
                _texto_si_no(base["item_is_new"]),
                _clave(p, "item_is_new"),
                False,
            )
        with col_nuevo_tienda:
            _derivado(
                cfg.ETIQUETAS["shop_item_is_new"],
                _texto_si_no(base["shop_item_is_new"]),
                _clave(p, "shop_item_is_new"),
                False,
            )

    with st.expander("Precio", expanded=True):
        _control(
            p,
            "item_price_last",
            reglas["item_price_last"],
            ajustar and reglas["item_price_last"]["editable"],
            False,
        )

    return _aplicar_ajustes(p, base, reglas, ajustar, False), base


# --- Matriz de varios pares --------------------------------------------------


def _prefijo_par(j: int) -> str:
    """Prefijo de session_state del par j de la matriz."""
    return f"m{j}"


def _borrar_par(j: int) -> None:
    """Elimina de session_state todos los valores del par j."""
    prefijo = f"{_prefijo_par(j)}_"
    for clave in [c for c in st.session_state if str(c).startswith(prefijo)]:
        del st.session_state[clave]


def _agregar_par() -> None:
    """Agrega un par típico al final de la matriz."""
    n = st.session_state["m_n"]
    if n < cfg.MAX_PARES:
        _borrar_par(n)
        inicializar_par(_prefijo_par(n))
        st.session_state["m_n"] = n + 1


def _quitar_par() -> None:
    """Quita el último par de la matriz."""
    n = st.session_state["m_n"]
    if n > 1:
        _borrar_par(n - 1)
        st.session_state["m_n"] = n - 1


def numero_pares() -> int:
    """Número de pares de la matriz (2 al inicio)."""
    st.session_state.setdefault("m_n", 2)
    return st.session_state["m_n"]


def botones_matriz() -> None:
    """Dibuja los botones + (agrega un par típico) y - (quita el último)."""
    n = numero_pares()
    col_mas, col_menos, col_texto = st.columns([1, 1, 6])
    col_mas.button(
        "**+**",
        on_click=_agregar_par,
        disabled=n >= cfg.MAX_PARES,
        help="Agrega un par típico al final",
        key="m_mas",
    )
    col_menos.button(
        "**−**",
        on_click=_quitar_par,
        disabled=n <= 1,
        help="Quita el último par",
        key="m_menos",
    )
    col_texto.caption(f"{n} de {cfg.MAX_PARES} pares como máximo.")


def matriz_pares() -> list[tuple[dict, dict]]:
    """Dibuja la matriz: cada fila es una variable y cada columna un par.

    Returns:
        Para cada par, la fila que se enviará al API y la fila calculada
        desde el historial.
    """
    n = numero_pares()
    prefijos = [_prefijo_par(j) for j in range(n)]
    for prefijo in prefijos:
        inicializar_par(prefijo)
    anchos = [2.2] + [1] * n

    def fila(etiqueta: str, dibujar: Callable[[int], Any]) -> list[Any]:
        columnas = st.columns(anchos, vertical_alignment="center")
        columnas[0].markdown(etiqueta)
        resultados = []
        for j in range(n):
            with columnas[j + 1]:
                resultados.append(dibujar(j))
        return resultados

    encabezado = st.columns(anchos)
    encabezado[0].markdown("**Variable**")
    for j in range(n):
        encabezado[j + 1].markdown(f"**Par {j + 1}**")

    with st.expander("Mes a predecir", expanded=True):
        meses = fila(
            cfg.ETIQUETAS["date_block_num"],
            lambda j: selector_mes(prefijos[j], True),
        )
        fila(
            cfg.ETIQUETAS["month"],
            lambda j: _derivado(
                cfg.ETIQUETAS["month"],
                cfg.MESES_ES[meses[j] % 12],
                _clave(prefijos[j], "month"),
                True,
            ),
        )

    with st.expander("Tienda y producto", expanded=True):
        tiendas = fila(
            cfg.ETIQUETAS["shop_id"],
            lambda j: selector_tienda(prefijos[j], meses[j], True),
        )
        fila(
            cfg.ETIQUETAS["shop_city"],
            lambda j: _derivado(
                cfg.ETIQUETAS["shop_city"],
                _texto_ciudad(tiendas[j]),
                _clave(prefijos[j], "shop_city"),
                True,
            ),
        )
        categorias = fila(
            cfg.ETIQUETAS["item_category_id"],
            lambda j: selector_categoria(prefijos[j], meses[j], True),
        )
        for var, campo in [
            ("item_cat_type", "tipo_es"),
            ("item_cat_subtype", "subtipo_es"),
        ]:
            fila(
                cfg.ETIQUETAS[var],
                lambda j, var=var, campo=campo: _derivado(
                    cfg.ETIQUETAS[var],
                    _texto_tipo(categorias[j], campo),
                    _clave(prefijos[j], var),
                    True,
                ),
            )
        productos = fila(
            cfg.ETIQUETAS["item_id"],
            lambda j: selector_producto(
                prefijos[j], meses[j], categorias[j], True
            ),
        )

    bases = [
        data.calcular_variables(meses[j], tiendas[j], productos[j])
        for j in range(n)
    ]
    reglas = [data.reglas_edicion(b) for b in bases]

    with st.expander("Historial de ventas", expanded=True):
        st.caption(
            "Se calcula automáticamente con las ventas anteriores al mes de "
            "cada par. Un campo vacío significa No disponible."
        )
        ajustes = fila(
            "Ajustar manualmente",
            lambda j: st.toggle(
                "Ajustar manualmente",
                key=_clave(prefijos[j], "ajustar"),
                label_visibility="collapsed",
            ),
        )
        for j in range(n):
            _sincronizar(prefijos[j], bases[j], reglas[j], ajustes[j], True)
        for var in VARIABLES_LAG + VARIABLES_PROMEDIO + ["item_age"]:
            fila(
                cfg.ETIQUETAS[var],
                lambda j, var=var: _control(
                    prefijos[j],
                    var,
                    reglas[j][var],
                    ajustes[j] and reglas[j][var]["editable"],
                    True,
                ),
            )
        for var in ["item_is_new", "shop_item_is_new"]:
            fila(
                cfg.ETIQUETAS[var],
                lambda j, var=var: _derivado(
                    cfg.ETIQUETAS[var],
                    _texto_si_no(bases[j][var]),
                    _clave(prefijos[j], var),
                    True,
                ),
            )

    with st.expander("Precio", expanded=True):
        fila(
            cfg.ETIQUETAS["item_price_last"],
            lambda j: _control(
                prefijos[j],
                "item_price_last",
                reglas[j]["item_price_last"],
                ajustes[j] and reglas[j]["item_price_last"]["editable"],
                True,
            ),
        )

    return [
        (
            _aplicar_ajustes(
                prefijos[j], bases[j], reglas[j], ajustes[j], True
            ),
            bases[j],
        )
        for j in range(n)
    ]
