"""Estilos visuales de la web app (tarjetas del menú lateral)."""

import streamlit as st

# Colores semitransparentes y un azul intermedio: se ven bien en el tema
# claro y en el oscuro, así que no hace falta volver a inyectar el CSS
# cuando el usuario cambia de tema.
BORDE = "rgba(128, 145, 165, 0.35)"
FONDO = "rgba(128, 145, 165, 0.08)"
SELECCION = "#3D7DAA"

# Streamlit aplica la paleta del tema a las gráficas al dibujarlas, pero no
# las redibuja cuando el usuario cambia de tema (issue #11920 de Streamlit).
# Este script detecta el cambio por el color de fondo y recarga la página;
# el tema elegido se conserva en el navegador.
SCRIPT_TEMA = """
<script>
(function () {
  if (window.__vigilarTema) { return; }
  window.__vigilarTema = true;
  function oscuro() {
    const app = document.querySelector(".stApp");
    if (!app) { return null; }
    const rgb = getComputedStyle(app).backgroundColor.match(/\\d+/g);
    if (!rgb) { return null; }
    const luz = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2];
    return luz < 128;
  }
  let inicial = null;
  setInterval(function () {
    const actual = oscuro();
    if (actual === null) { return; }
    if (inicial === null) { inicial = actual; return; }
    if (actual !== inicial) { window.location.reload(); }
  }, 1000);
})();
</script>
"""


def aplicar_estilos() -> None:
    """Inyecta el CSS que dibuja cada sección del menú como tarjeta."""
    st.html(
        f"""
        <style>
        section[data-testid="stSidebar"] div[role="radiogroup"] {{
            gap: 0.7rem;
            width: 100%;
        }}
        /* Cada opción del menú (etiqueta y frase) se dibuja como tarjeta */
        section[data-testid="stSidebar"] div[role="radiogroup"] > div {{
            width: 100%;
            padding: 0.8rem 0.9rem;
            border: 1px solid {BORDE};
            border-radius: 0.75rem;
            background: {FONDO};
        }}
        section[data-testid="stSidebar"]
        div[role="radiogroup"] > div[data-selected="true"] {{
            border-color: {SELECCION};
            box-shadow: inset 4px 0 0 {SELECCION};
        }}
        section[data-testid="stSidebar"] [data-testid="stRadioOption"]
        > div > div:first-child {{
            display: none;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadioOption"] p {{
            font-size: 1.05rem;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadioCaption"] {{
            margin-left: 0;
            padding-left: 0;
        }}
        </style>
        """
    )
    st.html(SCRIPT_TEMA, unsafe_allow_javascript=True)
