import os
import time
import urllib.parse
import subprocess
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr

import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv

load_dotenv()

try:
    import streamlit as st
except ImportError:
    st = None


def obtener_variable(nombre: str, default: str = "") -> str:
    """Lee primero desde Streamlit Secrets (nube) y luego desde .env (local)."""
    if st is not None:
        try:
            if nombre in st.secrets:
                return str(st.secrets[nombre])
        except Exception:
            pass
    return os.getenv(nombre, default)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SPREADSHEET_NAME = obtener_variable("SPREADSHEET_NAME", "PERSONAL 30/60/90")
SHEET_NAME = obtener_variable("SHEET_NAME", "BD TIEMPO REAL")
CREDENTIALS_FILE = obtener_variable("GOOGLE_CREDENTIALS_FILE", "credenciales.json")

FORMS = {
    "30": obtener_variable("FORM_30", ""),
    "60": obtener_variable("FORM_60", ""),
    "90": obtener_variable("FORM_90", ""),
}

SMTP_EMAIL = obtener_variable("SMTP_EMAIL", "")
SMTP_PASSWORD = obtener_variable("SMTP_APP_PASSWORD", "")

ADB_PATH = os.path.join(BASE_DIR, "adb.exe")

# Coordenadas verificadas del botón verde Enviar en Samsung Galaxy A05s (1080x2400)
WSP_SEND_X = "1005"
WSP_SEND_Y = "2230"


# ==========================================
# 1. GOOGLE SHEETS
# ==========================================
def conectar_sheet():
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive",
    ]
    creds_dict = None
    if st is not None:
        try:
            if "gcp_service_account" in st.secrets:
                creds_dict = dict(st.secrets["gcp_service_account"])
        except Exception:
            pass

    if creds_dict:
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
    else:
        ruta_cred = (
            CREDENTIALS_FILE
            if os.path.isabs(CREDENTIALS_FILE)
            else os.path.join(BASE_DIR, CREDENTIALS_FILE)
        )
        creds = ServiceAccountCredentials.from_json_keyfile_name(ruta_cred, scope)

    client = gspread.authorize(creds)
    return client.open(SPREADSHEET_NAME).worksheet(SHEET_NAME)


def obtener_datos() -> pd.DataFrame:
    sheet = conectar_sheet()
    records = sheet.get_all_records()
    df = pd.DataFrame(records)
    # Fila 1 = encabezados, los datos empiezan en la fila 2
    df["FILA_SHEET"] = df.index + 2
    return df


def actualizar_estado_sheet(
    fila: int,
    etapa: str,
    nuevo_estado: str = "ENVIADO",
    origen: str = "",
):
    sheet = conectar_sheet()
    headers = sheet.row_values(1)

    # Escribe en ENVÍO_30 / ENVÍO_60 / ENVÍO_90 para no pisar fórmulas de ESTADO_X
    col_envio = f"ENVÍO_{etapa}"
    if col_envio not in headers:
        raise ValueError(f"No se encontró la columna '{col_envio}' en el Google Sheet.")
    sheet.update_cell(fila, headers.index(col_envio) + 1, nuevo_estado)

    # Registra cierre limpio en TRIGGER_PUSH si la columna existe
    if "TRIGGER_PUSH" in headers:
        marca = datetime.now().strftime("%d/%m %H:%M")
        etiqueta = f"OK_SMTP ({etapa}d) | {origen} | {marca}" if origen else f"OK_SMTP ({etapa}d) | {marca}"
        sheet.update_cell(fila, headers.index("TRIGGER_PUSH") + 1, etiqueta)


# ==========================================
# 2. CONTROL ADB (SAMSUNG GALAXY A05s - SOLO LOCAL)
# ==========================================
def ejecutar_adb(args: list[str], device_id: str | None = None, timeout: int = 15) -> tuple[bool, str]:
    if not os.path.exists(ADB_PATH):
        return False, "ADB no disponible en entorno en la nube."

    cmd = [ADB_PATH]
    if device_id:
        cmd += ["-s", device_id]
    cmd += args

    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        salida = (res.stdout + res.stderr).strip()
        return res.returncode == 0, salida
    except Exception as e:
        return False, str(e)


def verificar_dispositivo_adb() -> tuple[bool, str]:
    ok, salida = ejecutar_adb(["devices"])
    if not ok:
        return False, f"Error ejecutando ADB: {salida}"

    lineas = [l.strip() for l in salida.splitlines()[1:] if l.strip()]
    conectados = [l.split()[0] for l in lineas if "\tdevice" in l or l.endswith(" device")]

    if conectados:
        # Si existe la sesión automática mDNS (adb-..._tcp), priorizarla por estabilidad
        mdns = [d for d in conectados if "_adb-tls-connect._tcp" in d]
        return True, (mdns[0] if mdns else conectados[0])

    return False, "Ningún dispositivo autorizado en estado 'device'."


def formatear_telefono_pe(telefono: str) -> str:
    limpio = "".join(filter(str.isdigit, str(telefono)))
    if limpio.startswith("51") and len(limpio) == 11:
        return limpio
    if len(limpio) == 9 and limpio.startswith("9"):
        return f"51{limpio}"
    return limpio


def enviar_whatsapp_adb(telefono: str, mensaje: str) -> tuple[bool, str]:
    conectado, device_id = verificar_dispositivo_adb()
    if not conectado:
        return False, device_id

    numero = formatear_telefono_pe(telefono)
    if len(numero) < 11:
        return False, f"Número celular inválido o vacío: '{telefono}'"

    texto_codificado = urllib.parse.quote(mensaje, safe="")
    # Comillas simples dentro de la cadena para que el shell de Android no corte en '&'
    uri = f"'https://api.whatsapp.com/send?phone={numero}&text={texto_codificado}'"

    # Despertar pantalla si está apagada
    ejecutar_adb(["shell", "input", "keyevent", "224"], device_id=device_id)
    time.sleep(0.5)

    # Abrir chat directo en WhatsApp con el mensaje precargado
    ok, out = ejecutar_adb(
        ["shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", uri, "com.whatsapp"],
        device_id=device_id,
    )
    if not ok:
        return False, f"Fallo al abrir WhatsApp: {out}"

    # Esperar a que cargue el chat
    time.sleep(4.0)

    # Toque directo al botón verde Enviar (Galaxy A05s 1080x2400)
    ejecutar_adb(["shell", "input", "tap", WSP_SEND_X, WSP_SEND_Y], device_id=device_id)
    time.sleep(1.5)

    return True, f"WhatsApp enviado a +{numero}"


def _resolver_ruta_audio(etapa: str) -> str | None:
    candidatos = [
        os.path.join(BASE_DIR, "audios", f"{etapa}.mp3"),
        os.path.join(BASE_DIR, f"{etapa}.mp3"),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return os.path.abspath(ruta)
    return None


def realizar_llamada_con_audio_adb(
    telefono: str,
    etapa: str,
    duracion_audio_seg: int = 25,
    espera_contestar_seg: int = 10,
) -> tuple[bool, str]:
    conectado, device_id = verificar_dispositivo_adb()
    if not conectado:
        return False, device_id

    limpio = formatear_telefono_pe(telefono)
    if len(limpio) < 11:
        return False, f"Número celular inválido o vacío: '{telefono}'"

    ruta_audio = _resolver_ruta_audio(str(etapa))
    if not ruta_audio:
        return False, f"No se encontró {etapa}.mp3 en '{os.path.join(BASE_DIR, 'audios')}' ni en la raíz."

    numero = f"+{limpio}"

    # 1. Despertar pantalla e iniciar llamada telefónica en el Galaxy A05s
    ejecutar_adb(["shell", "input", "keyevent", "224"], device_id=device_id)
    ok, out = ejecutar_adb(
        ["shell", "am", "start", "-a", "android.intent.action.CALL", "-d", f"tel:{numero}"],
        device_id=device_id,
    )
    if not ok:
        return False, f"Error iniciando llamada: {out}"

    # 2. Esperar a que el colaborador conteste
    time.sleep(espera_contestar_seg)

    # 3. Reproducir el MP3 desde Windows (entra al celular por el cable puente 3.5mm TRRS)
    ruta_ps = ruta_audio.replace("'", "''")
    comando_audio = (
        "Add-Type -AssemblyName presentationCore; "
        "$p = New-Object System.Windows.Media.MediaPlayer; "
        f"$p.Open([uri]'{ruta_ps}'); "
        "Start-Sleep -Milliseconds 500; "
        "$p.Play(); "
        f"Start-Sleep -Seconds {int(duracion_audio_seg)}; "
        "$p.Stop(); "
        "$p.Close()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", comando_audio],
        check=False,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )

    # 4. Colgar llamada automáticamente (KEYCODE_ENDCALL = 6)
    ejecutar_adb(["shell", "input", "keyevent", "6"], device_id=device_id)
    time.sleep(1.5)

    return True, f"Llamada y audio {etapa}.mp3 ejecutados para {numero}"


# ==========================================
# 3. CORREO ELECTRÓNICO (GMAIL SMTP)
# ==========================================
def construir_mensaje_texto(nombre: str, etapa: str) -> str:
    link = FORMS.get(str(etapa), "")
    return (
        f"Hola {nombre}, te saludamos de People & Talent de OCA Global Perú. "
        f"Has cumplido tus primeros {etapa} días con nosotros y queremos conocer tu experiencia. "
        f"Por favor completa esta breve encuesta (2 min): {link}"
    )


def enviar_correo_html(destinatario: str, nombre: str, etapa: str) -> tuple[bool, str]:
    if not destinatario or "@" not in str(destinatario):
        return False, "Correo electrónico inválido o vacío."

    if not SMTP_EMAIL or not SMTP_PASSWORD:
        return False, "Faltan credenciales SMTP_EMAIL o SMTP_APP_PASSWORD."

    link = FORMS.get(str(etapa), "")
    asunto = f"OCA Global Perú | Seguimiento de Incorporación ({etapa} días) - {nombre}"

    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
        <div style="max-width: 600px; margin: auto; border: 1px solid #e0e0e0; border-radius: 8px; padding: 24px;">
          <h2 style="color: #004b87; margin-top: 0;">¡Hola, {nombre}!</h2>
          <p>En <strong>OCA Global Perú</strong> valoramos mucho tu integración al equipo. Ya has cumplido tus primeros <strong>{etapa} días</strong> con nosotros y nos encantaría conocer cómo ha sido tu experiencia hasta ahora.</p>
          <p>Te tomará menos de 2 minutos completar nuestra encuesta de seguimiento:</p>
          <p style="text-align: center; margin: 28px 0;">
            <a href="{link}" style="background-color: #004b87; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold;">
              Completar Encuesta ({etapa} días)
            </a>
          </p>
          <p style="font-size: 12px; color: #777;">Si el botón no funciona, copia y pega este enlace en tu navegador:<br>{link}</p>
          <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
          <p style="font-size: 12px; color: #555; margin-bottom: 0;">Atentamente,<br><strong>People & Talent — OCA Global Perú</strong></p>
        </div>
      </body>
    </html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = asunto
    msg["From"] = formataddr(("No-Reply | Gestión Humana OCA Global", SMTP_EMAIL))
    msg["To"] = destinatario
    msg["Reply-To"] = "no-reply@ocaglobal.com"
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.sendmail(SMTP_EMAIL, destinatario, msg.as_string())
        return True, f"Correo enviado a {destinatario}"
    except Exception as e:
        return False, f"Error SMTP: {e}"


# ==========================================
# 4. ORQUESTADOR UNIFICADO (1 CLIC)
# ==========================================
def procesar_colaborador(
    fila: int,
    nombre: str,
    telefono: str,
    correo: str,
    etapa: str,
    origen: str = "Streamlit Manual",
    usar_wsp: bool = True,
    usar_mail: bool = True,
    usar_llamada: bool = True,
    duracion_audio: int = 25,
) -> dict:
    resultados = {
        "nombre": nombre,
        "etapa": etapa,
        "origen": origen,
        "wsp": "Omitido",
        "mail": "Omitido",
        "llamada": "Omitido",
        "sheet": "Sin cambios",
    }
    algun_exito = False

    if usar_mail:
        ok_m, msg_m = enviar_correo_html(correo, nombre, etapa)
        resultados["mail"] = f"✅ {msg_m}" if ok_m else f"❌ {msg_m}"
        if ok_m:
            algun_exito = True

    if usar_wsp:
        texto = construir_mensaje_texto(nombre, etapa)
        ok_w, msg_w = enviar_whatsapp_adb(telefono, texto)
        resultados["wsp"] = f"✅ {msg_w}" if ok_w else f"❌ {msg_w}"
        if ok_w:
            algun_exito = True

    if usar_llamada:
        ok_l, msg_l = realizar_llamada_con_audio_adb(telefono, etapa, duracion_audio)
        resultados["llamada"] = f"✅ {msg_l}" if ok_l else f"❌ {msg_l}"
        if ok_l:
            algun_exito = True

    if algun_exito:
        try:
            actualizar_estado_sheet(fila, etapa, "ENVIADO", origen=origen)
            resultados["sheet"] = f"✅ ENVÍO_{etapa} -> ENVIADO"
        except Exception as e:
            resultados["sheet"] = f"⚠️ Error Sheet: {e}"

    return resultados