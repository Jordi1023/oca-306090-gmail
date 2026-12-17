import time
import streamlit as st
import os
import hmac
from dotenv import load_dotenv

load_dotenv()
from backend import (
    obtener_datos,
    conectar_sheet,
    verificar_dispositivo_adb,
    procesar_colaborador,
)

st.set_page_config(
    page_title="OCA Global | Seguimiento 30/60/90",
    page_icon="🔴",
    layout="wide",
)
# ====================================================================
# CONTROL DE ACCESO (LOGIN OCA GLOBAL)
# ====================================================================
def cargar_usuarios() -> dict[str, str]:
    raw = os.getenv("APP_USERS", "")
    usuarios = {}
    for par in raw.split(","):
        if ":" in par:
            u, p = par.split(":", 1)
            usuarios[u.strip().lower()] = p.strip()
    return usuarios


def requerir_login():
    if st.session_state.get("autenticado"):
        return

    st.markdown(
        """
        <style>
        .stApp { background: linear-gradient(180deg, #061829 0%, #092540 100%); }
        .login-brand { text-align: center; margin-bottom: 18px; }
        .login-wordmark { font-size: 38px; font-weight: 800; letter-spacing: 2px; color: #FFFFFF; line-height: 1; }
        .login-wordmark span { color: #DE473C; }
        .login-sub { font-size: 12px; letter-spacing: 5px; color: #CBD5E1; margin-top: 4px; }
        .login-title { font-size: 15px; color: #94A3B8; margin-top: 10px; }
        div[data-testid="stForm"] {
            background-color: #0B3356;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-top: 4px solid #DE473C;
            border-radius: 12px;
            padding: 28px;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, col_centro, _ = st.columns([1.2, 1.4, 1.2])
    with col_centro:
        st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)
        st.markdown(
            """
            <div class="login-brand">
                <div class="login-wordmark">OC<span>A</span></div>
                <div class="login-sub">GLOBAL</div>
                <div class="login-title">Acceso · Seguimiento 30 / 60 / 90 Días</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_oca"):
            usuario = st.text_input("Usuario", placeholder="Ej. jota")
            clave = st.text_input("Contraseña", type="password", placeholder="••••••••")
            entrar = st.form_submit_button("Ingresar", type="primary", use_container_width=True)

        if entrar:
            usuarios = cargar_usuarios()
            user_key = usuario.strip().lower()
            if user_key in usuarios and hmac.compare_digest(usuarios[user_key], clave):
                st.session_state["autenticado"] = True
                st.session_state["usuario_actual"] = user_key
                st.rerun()
            else:
                st.error("Usuario o contraseña incorrectos.")

    st.stop()


requerir_login()
# ====================================================================
# ESTILOS CORPORATIVOS OCA GLOBAL (MODO OSCURO)
# Pantone 540 C: #0B3356 | Pantone Warm Red C: #DE473C | Font: Inter
# ====================================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', Arial, sans-serif !important;
    }

    /* Fondo principal con degradado corporativo sutil */
    .stApp {
        background: linear-gradient(180deg, #061829 0%, #092540 100%);
    }

    /* Sidebar en Pantone 540 C exacto */
    section[data-testid="stSidebar"] {
        background-color: #0B3356 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }

    /* Banner superior estilo OCA Global */
    .oca-header {
        background: linear-gradient(135deg, #0B3356 0%, #07223B 100%);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-left: 5px solid #DE473C;
        border-radius: 12px;
        padding: 20px 26px;
        margin-bottom: 22px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
    }
    .oca-brand {
        display: flex;
        flex-direction: column;
        line-height: 1.05;
    }
    .oca-wordmark {
        font-size: 32px;
        font-weight: 800;
        letter-spacing: 2px;
        color: #FFFFFF;
    }
    .oca-wordmark span {
        color: #DE473C;
    }
    .oca-sub {
        font-size: 12px;
        font-weight: 300;
        letter-spacing: 5px;
        color: #CBD5E1;
        margin-top: 2px;
    }
    .oca-title-block {
        text-align: right;
    }
    .oca-app-title {
        font-size: 18px;
        font-weight: 700;
        color: #FFFFFF;
        margin: 0;
    }
    .oca-app-caption {
        font-size: 13px;
        color: #94A3B8;
        margin: 2px 0 0 0;
    }

    /* Tarjetas de métricas */
    div[data-testid="stMetric"] {
        background-color: rgba(11, 51, 86, 0.72);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-top: 3px solid #DE473C;
        border-radius: 10px;
        padding: 14px 18px;
    }
    div[data-testid="stMetricLabel"] {
        color: #CBD5E1 !important;
        font-weight: 600;
    }
    div[data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-weight: 700;
    }

    /* Botones primarios en Pantone Warm Red C */
    button[kind="primary"] {
        background-color: #DE473C !important;
        border: none !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        transition: all 0.2s ease;
    }
    button[kind="primary"]:hover {
        background-color: #C43B31 !important;
        box-shadow: 0 4px 14px rgba(222, 71, 60, 0.35);
    }

    /* Pestañas */
    button[data-baseweb="tab"] {
        font-weight: 600 !important;
        color: #CBD5E1 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #FFFFFF !important;
        border-bottom-color: #DE473C !important;
    }

    /* Inputs y Dataframes */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        overflow: hidden;
    }
    </style>

    <div class="oca-header">
        <div class="oca-brand">
            <div class="oca-wordmark">OC<span>A</span></div>
            <div class="oca-sub">GLOBAL</div>
        </div>
        <div class="oca-title-block">
            <p class="oca-app-title">Seguimiento de Incorporación 30 / 60 / 90 Días</p>
            <p class="oca-app-caption">People & Talent · Automatización WhatsApp, Correo y Llamadas</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ====================================================================
# BARRA LATERAL
# ====================================================================
with st.sidebar:
    st.markdown("### 🔌 Estado del Sistema")
    if st.button("Verificar Samsung A05s (ADB)", use_container_width=True):
        ok, msg = verificar_dispositivo_adb()
        if ok:
            st.success(f"Conectado: `{msg}`")
        else:
            st.error(msg)

    st.divider()
    st.markdown("### 🔗 Puente AppSheet / Apps Script")
    modo_escucha = st.toggle("Escuchar órdenes de AppSheet en vivo", value=False)
    duracion_audio = st.number_input("Duración audio llamada (seg)", min_value=5, max_value=120, value=25)

    st.divider()
    st.markdown("### 📡 Canales para disparo manual")
    canal_wsp = st.checkbox("WhatsApp (vía ADB)", value=True)
    canal_mail = st.checkbox("Correo HTML (SMTP)", value=True)
    canal_llamada = st.checkbox("Llamada + Audio (ADB + PC)", value=True)

    st.divider()
    if st.button("🔄 Recargar Google Sheet", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    
    st.divider()
    st.caption(f"👤 Sesión activa: **{st.session_state.get('usuario_actual', '')}**")
    if st.button("🔒 Cerrar sesión", use_container_width=True):
        st.session_state["autenticado"] = False
        st.session_state.pop("usuario_actual", None)
        st.rerun()


@st.cache_data(ttl=10)
def cargar_bd():
    return obtener_datos()


try:
    df = cargar_bd()
except Exception as e:
    st.error(f"Error conectando a Google Sheets: {e}")
    st.stop()

if df.empty:
    st.warning("La hoja de Google Sheets no tiene registros.")
    st.stop()

# ====================================================================
# MÉTRICAS RESUMEN
# ====================================================================
def contar_pendientes(etapa: str) -> int:
    col = f"ENVÍO_{etapa}"
    if col not in df.columns:
        return 0
    return int((df[col].astype(str).str.upper().str.strip() == "PENDIENTE").sum())

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Colaboradores", len(df))
m2.metric("Pendientes 30 días", contar_pendientes("30"))
m3.metric("Pendientes 60 días", contar_pendientes("60"))
m4.metric("Pendientes 90 días", contar_pendientes("90"))

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

# ====================================================================
# CONEXIÓN DIRECTA CON CODIGO.GS (COLA ADB_PENDIENTE EN TRIGGER_PUSH)
# ====================================================================
if modo_escucha and "TRIGGER_PUSH" in df.columns:
    cola_gs = df[df["TRIGGER_PUSH"].astype(str).str.startswith("ADB_PENDIENTE|")]
    if not cola_gs.empty:
        st.warning(f"⚡ Orden recibida desde AppSheet / Apps Script ({len(cola_gs)} en cola). Ejecutando en Samsung A05s...")
        sheet = conectar_sheet()
        headers = sheet.row_values(1)
        col_trigger_idx = headers.index("TRIGGER_PUSH") + 1

        for _, row in cola_gs.iterrows():
            fila = int(row["FILA_SHEET"])
            partes = str(row["TRIGGER_PUSH"]).split("|")
            etapa = partes[1].strip() if len(partes) > 1 else "30"
            origen = partes[2].strip() if len(partes) > 2 else "AppSheet"
            nombre = str(row.get("TRABAJADOR", "Colaborador"))

            sheet.update_cell(fila, col_trigger_idx, f"PROCESANDO_ADB ({etapa}d)...")
            procesar_colaborador(
                fila=fila,
                nombre=nombre,
                telefono=str(row.get("CELULAR", "")),
                correo=str(row.get("CORREO_DESTINO", "")),
                etapa=etapa,
                origen=origen,
                usar_wsp=True,
                usar_mail=False,
                usar_llamada=True,
                duracion_audio=duracion_audio,
            )
            st.toast(f"✅ {nombre} ({etapa}d) completado desde {origen}")

        st.cache_data.clear()
        st.rerun()

# ====================================================================
# HELPER DE ALERTAS (30 / 60 / 90 DÍAS)
# ====================================================================
def obtener_pendientes_fila(row) -> list[str]:
    pendientes = []
    for etapa in ["30", "60", "90"]:
        col = f"ENVÍO_{etapa}"
        if col in row and str(row[col]).upper().strip() == "PENDIENTE":
            pendientes.append(f"{etapa}d")
    return pendientes


# ====================================================================
# INTERFAZ MANUAL DE RESPALDO Y MONITOREO
# ====================================================================
tab_ind, tab_masivo, tab_bd = st.tabs(["👤 Envío Individual", "🚀 Envío Masivo", "📊 Base de Datos"])

with tab_ind:
    st.subheader("Disparo Individual Manual")

    # Ordena primero a quienes tienen alertas pendientes y luego alfabéticamente
    df_ind = df.copy()
    df_ind["_PENDIENTES"] = df_ind.apply(obtener_pendientes_fila, axis=1)
    df_ind["_TIENE_PEND"] = df_ind["_PENDIENTES"].apply(lambda x: len(x) > 0)
    df_ind = df_ind.sort_values(by=["_TIENE_PEND", "TRABAJADOR"], ascending=[False, True])

    def formatear_nombre(idx):
        row = df_ind.loc[idx]
        nombre = str(row.get("TRABAJADOR", "")).strip()
        pend = row["_PENDIENTES"]
        if pend:
            return f"🔴 {nombre}  —  PENDIENTE: {', '.join(pend)}"
        return nombre

    col1, col2 = st.columns([2, 1])

    with col1:
        idx_sel = st.selectbox(
            "Selecciona colaborador:",
            options=df_ind.index.tolist(),
            format_func=formatear_nombre,
        )
        fila_datos = df_ind.loc[idx_sel]

    pend_sel = fila_datos["_PENDIENTES"]
    etapas_opciones = ["30", "60", "90"]
    # Selecciona automáticamente la etapa pendiente si existe
    default_etapa_idx = etapas_opciones.index(pend_sel[0].replace("d", "")) if pend_sel else 0

    with col2:
        etapa_ind = st.selectbox("Etapa de seguimiento:", etapas_opciones, index=default_etapa_idx)

    nombre_val = str(fila_datos.get("TRABAJADOR", "")).strip()
    tel_val = str(fila_datos.get("CELULAR", ""))
    mail_val = str(fila_datos.get("CORREO_DESTINO", ""))

    if pend_sel:
        st.warning(f"🔔 **Alerta:** **{nombre_val}** tiene seguimiento pendiente de **{', '.join(pend_sel)}**.")

    c1, c2, c3, c4 = st.columns(4)
    c1.text_input("Celular", value=tel_val, disabled=True)
    c2.text_input("Correo Destino", value=mail_val, disabled=True)
    c3.text_input(f"ENVÍO_{etapa_ind}", value=str(fila_datos.get(f"ENVÍO_{etapa_ind}", "")), disabled=True)
    c4.text_input("TRIGGER_PUSH", value=str(fila_datos.get("TRIGGER_PUSH", "")), disabled=True)

    if st.button("▶️ Ejecutar Seguimiento Ahora", type="primary"):
        with st.spinner(f"Procesando a {nombre_val} (Etapa {etapa_ind} días)..."):
            res = procesar_colaborador(
                fila=int(fila_datos["FILA_SHEET"]),
                nombre=nombre_val,
                telefono=tel_val,
                correo=mail_val,
                etapa=etapa_ind,
                origen="Streamlit Manual",
                usar_wsp=canal_wsp,
                usar_mail=canal_mail,
                usar_llamada=canal_llamada,
                duracion_audio=duracion_audio,
            )
        st.success("Proceso finalizado:")
        st.json(res)
        st.cache_data.clear()

with tab_masivo:
    st.subheader("Envío Masivo por Etapa (Solo PENDIENTE)")
    etapa_masiva = st.selectbox("Selecciona etapa:", ["30", "60", "90"], key="etapa_masiva")
    col_envio = f"ENVÍO_{etapa_masiva}"

    if col_envio not in df.columns:
        st.warning(f"No existe la columna `{col_envio}`.")
    else:
        pendientes = df[df[col_envio].astype(str).str.upper().str.strip() == "PENDIENTE"]
        st.info(f"Colaboradores en `PENDIENTE` para **{etapa_masiva} días**: **{len(pendientes)}**")
        cols_vista = [
            c
            for c in ["TRABAJADOR", "DIVISION", "CELULAR", "CORREO_DESTINO", col_envio, "TRIGGER_PUSH"]
            if c in df.columns
        ]
        st.dataframe(pendientes[cols_vista], use_container_width=True, hide_index=True)

        pausa = st.slider("Pausa entre colaboradores (segundos)", 3, 20, 5)
        if st.button("🚀 Iniciar Campaña Masiva", type="primary", disabled=len(pendientes) == 0):
            barra = st.progress(0)
            historial = []
            for i, (_, row) in enumerate(pendientes.iterrows()):
                res = procesar_colaborador(
                    fila=int(row["FILA_SHEET"]),
                    nombre=str(row.get("TRABAJADOR", "")),
                    telefono=str(row.get("CELULAR", "")),
                    correo=str(row.get("CORREO_DESTINO", "")),
                    etapa=etapa_masiva,
                    origen="Streamlit Masivo",
                    usar_wsp=canal_wsp,
                    usar_mail=canal_mail,
                    usar_llamada=canal_llamada,
                    duracion_audio=duracion_audio,
                )
                historial.append(res)
                barra.progress((i + 1) / len(pendientes))
                if i < len(pendientes) - 1:
                    time.sleep(pausa)
            st.success("✅ Campaña completada.")
            st.dataframe(historial, use_container_width=True, hide_index=True)
            st.cache_data.clear()

with tab_bd:
    df_vista = df.copy()
    df_vista.insert(
        0,
        "ALERTA",
        df_vista.apply(
            lambda r: f"🔴 PENDIENTE: {', '.join(obtener_pendientes_fila(r))}"
            if obtener_pendientes_fila(r)
            else "✅ Al día",
            axis=1,
        ),
    )
    if "TRABAJADOR" in df_vista.columns:
        cols = ["ALERTA", "TRABAJADOR"] + [
            c for c in df_vista.columns if c not in ["ALERTA", "TRABAJADOR", "FILA_SHEET"]
        ]
        df_vista = df_vista[cols]
    st.dataframe(df_vista, use_container_width=True, hide_index=True)

# Auto-refresco cada 8 segundos solo cuando actives el puente con AppSheet
if modo_escucha:
    time.sleep(8)
    st.rerun()