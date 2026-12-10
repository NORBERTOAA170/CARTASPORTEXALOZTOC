import datetime as dt
import os
import tempfile
from zoneinfo import ZoneInfo
import requests
import streamlit as st

try:
    from supabase import create_client
    SUPABASE_DISPONIBLE = True
except ImportError:
    SUPABASE_DISPONIBLE = False

try:
    from fpdf import FPDF
    FPDF_DISPONIBLE = True
except ImportError:
    FPDF_DISPONIBLE = False

try:
    import qrcode
    QRCODE_DISPONIBLE = True
except ImportError:
    QRCODE_DISPONIBLE = False

st.set_page_config(
    page_title="Carta Porte - Gas Xaloztoc",
    layout="wide"
)

CONTRASENA_XALOZTOC = "XALOZTOC"
RUTA_LOCAL_XALOZTOC = r"C:\Users\SISTEMA NAUPA\Desktop\Cartas porte Xaloztoc"

SUPABASE_URL = "https://unjvdwolxsxsakvbroxt.supabase.co"
SUPABASE_KEY = "sb_publishable_bzvU-oe_TEAhzb3ewbhkHA_xrtAyI5G"


@st.cache_resource
def init_supabase():
    if SUPABASE_DISPONIBLE and SUPABASE_KEY:
        try:
            return create_client(SUPABASE_URL, SUPABASE_KEY)
        except Exception:
            return None
    return None


supabase = init_supabase()

TABLA_FOLIOS = "folios_xaloztoc"
TABLA_CARTAS = "cartas_xaloztoc"
TABLA_CATALOGO = "catalogo_choferes_xaloztoc"


def obtener_ruta_logo_xaloztoc():
    try:
        dir_script = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        dir_script = ""

    carpetas = [dir_script, os.getcwd(), RUTA_LOCAL_XALOZTOC]
    extensiones = [".png", ".jpg", ".jpeg", ".webp"]
    nombres = ["Logo Xaloztoc", "logo xaloztoc", "LOGO XALOZTOC", "logo_xaloztoc", "logo"]

    for carpeta in carpetas:
        if not carpeta or not os.path.isdir(carpeta):
            continue
        for nombre in nombres:
            for ext in extensiones:
                ruta = os.path.join(carpeta, f"{nombre}{ext}")
                if os.path.exists(ruta):
                    return ruta
        try:
            for archivo in os.listdir(carpeta):
                base, ext = os.path.splitext(archivo)
                if base.strip().lower() in {"logo xaloztoc", "logo_xaloztoc"} and ext.lower() in extensiones:
                    return os.path.join(carpeta, archivo)
        except Exception:
            pass
    return None


RUTA_LOGO = obtener_ruta_logo_xaloztoc()

if "auth_xaloztoc" not in st.session_state:
    st.session_state.auth_xaloztoc = False

if "catalogo_local_xaloztoc" not in st.session_state:
    st.session_state.catalogo_local_xaloztoc = []

if "historial_local_xaloztoc" not in st.session_state:
    st.session_state.historial_local_xaloztoc = []

if "folio_local_xaloztoc" not in st.session_state:
    st.session_state.folio_local_xaloztoc = 0

if "msg_catalogo_xaloztoc" not in st.session_state:
    st.session_state.msg_catalogo_xaloztoc = None

if "msg_historial_xaloztoc" not in st.session_state:
    st.session_state.msg_historial_xaloztoc = None


def siguiente_folio_supabase():
    if supabase is not None:
        try:
            res = supabase.table(TABLA_FOLIOS).select("ultimo_folio").eq("id", 1).execute()
            if res.data and len(res.data) > 0:
                ultimo = int(res.data[0]["ultimo_folio"])
                nuevo = ultimo + 1
                supabase.table(TABLA_FOLIOS).update({"ultimo_folio": nuevo}).eq("id", 1).execute()
                return f"{nuevo:07d}"
        except Exception:
            pass

    st.session_state.folio_local_xaloztoc += 1
    return f"{st.session_state.folio_local_xaloztoc:07d}"


def guardar_carta_supabase(datos):
    guardado_nube = False
    if supabase is not None:
        try:
            res = supabase.table(TABLA_CARTAS).insert(datos).execute()
            if res.data:
                datos = {**datos, "id": res.data[0].get("id")}
            guardado_nube = True
        except Exception as e:
            st.error(f"Error al guardar en Supabase: {e}")
            guardado_nube = False

    st.session_state.historial_local_xaloztoc.insert(0, datos)
    return guardado_nube


def cargar_historial_supabase():
    cartas_nube = []
    if supabase is not None:
        try:
            resp = supabase.table(TABLA_CARTAS).select("*").order("id", desc=True).execute()
            if resp.data is not None:
                cartas_nube = resp.data
                return cartas_nube
        except Exception:
            pass

    folios_nube = {c.get("folio") for c in cartas_nube}
    combinado = cartas_nube.copy()
    for item in st.session_state.historial_local_xaloztoc:
        if item.get("folio") not in folios_nube:
            combinado.insert(0, item)
    return combinado


def eliminar_carta_supabase(carta_id, folio):
    eliminado = False
    if supabase is not None:
        try:
            if carta_id is not None:
                supabase.table(TABLA_CARTAS).delete().eq("id", carta_id).execute()
                eliminado = True
            elif folio:
                supabase.table(TABLA_CARTAS).delete().eq("folio", folio).execute()
                eliminado = True
        except Exception as e:
            st.error(f"Error al eliminar en Supabase: {e}")
            return False

    st.session_state.historial_local_xaloztoc = [
        c for c in st.session_state.historial_local_xaloztoc
        if c.get("id") != carta_id and c.get("folio") != folio
    ]
    return eliminado or supabase is None


def cargar_catalogo_supabase():
    if supabase is not None:
        try:
            resp = supabase.table(TABLA_CATALOGO).select("*").order("id", desc=False).execute()
            if resp.data is not None:
                return resp.data
        except Exception:
            pass
    return st.session_state.catalogo_local_xaloztoc


def guardar_chofer_supabase(datos):
    if supabase is not None:
        try:
            supabase.table(TABLA_CATALOGO).insert(datos).execute()
            return True
        except Exception as e:
            st.error(f"Error al guardar operador en Supabase: {e}")
            return False

    nuevo_id = len(st.session_state.catalogo_local_xaloztoc) + 1
    st.session_state.catalogo_local_xaloztoc.append({"id": nuevo_id, **datos})
    return True


def actualizar_chofer_supabase(chofer_id, nombre_original, datos):
    if supabase is not None:
        try:
            if chofer_id is not None:
                res = supabase.table(TABLA_CATALOGO).update(datos).eq("id", chofer_id).execute()
                if res.data:
                    return True
            else:
                res = supabase.table(TABLA_CATALOGO).update(datos).eq("nombre", nombre_original).execute()
                if res.data:
                    return True
        except Exception as e:
            st.error(f"Error al actualizar operador en Supabase: {e}")
            return False

    for idx, item in enumerate(st.session_state.catalogo_local_xaloztoc):
        if (chofer_id is not None and item.get("id") == chofer_id) or item.get("nombre") == nombre_original:
            st.session_state.catalogo_local_xaloztoc[idx] = {**item, **datos}
            return True
    return False


def eliminar_chofer_supabase(chofer_id, nombre):
    if supabase is not None:
        try:
            if chofer_id is not None:
                supabase.table(TABLA_CATALOGO).delete().eq("id", chofer_id).execute()
                return True
            else:
                supabase.table(TABLA_CATALOGO).delete().eq("nombre", nombre).execute()
                return True
        except Exception as e:
            st.error(f"Error al eliminar operador en Supabase: {e}")
            return False

    st.session_state.catalogo_local_xaloztoc = [
        item for item in st.session_state.catalogo_local_xaloztoc
        if not ((chofer_id is not None and item.get("id") == chofer_id) or item.get("nombre") == nombre)
    ]
    return True


CATALOGO_LOCAL_CP = {
    "91400": {"colonia": "Perote Centro", "municipio": "Perote", "estado": "Veracruz", "pais": "México"},
    "91282": {"colonia": "El Limon", "municipio": "Perote", "estado": "Veracruz Llave", "pais": "México"},
    "91000": {"colonia": "Xalapa Enríquez Centro", "municipio": "Xalapa", "estado": "Veracruz", "pais": "México"},
    "72000": {"colonia": "Puebla Centro", "municipio": "Puebla", "estado": "Puebla", "pais": "México"},
}


@st.cache_data(show_spinner=False)
def consultar_cp_mexico(cp):
    cp = str(cp).strip()
    if not cp or len(cp) != 5 or not cp.isdigit():
        return {"colonia": "", "municipio": "", "estado": "", "pais": "México"}
    if cp in CATALOGO_LOCAL_CP:
        return CATALOGO_LOCAL_CP[cp]
    try:
        resp = requests.get(f"https://api.zippopotam.us/MX/{cp}", timeout=3.0)
        if resp.status_code == 200:
            places = resp.json().get("places", [])
            if places:
                colonia = places[0].get("place name", "")
                estado = places[0].get("state", "")
                return {"colonia": colonia, "municipio": estado, "estado": estado, "pais": "México"}
    except Exception:
        pass
    return {"colonia": "", "municipio": "", "estado": "", "pais": "México"}


def safe_str(val):
    if val is None:
        return ""
    texto = str(val).replace("–", "-").replace("—", "-")
    return texto.encode("latin-1", "replace").decode("latin-1")


def generar_qr_tempfile(contenido):
    if not QRCODE_DISPONIBLE:
        return None
    try:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=3,
            border=1,
        )
        qr.add_data(contenido)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        img.save(tmp.name, format="PNG")
        tmp.close()
        return tmp.name
    except Exception:
        return None


def generar_pdf(d):
    qr_path = None
    try:
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()

        if RUTA_LOGO and os.path.exists(RUTA_LOGO):
            try:
                pdf.image(RUTA_LOGO, 12, 8, 34)
            except Exception:
                pass

        razon_social = d.get("nombre_emisor") or "GAS XALOZTOC"
        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 8, safe_str(razon_social.upper()), align="C", ln=True)
        pdf.set_font("helvetica", "B", 11)
        pdf.cell(0, 6, safe_str("CARTA PORTE"), align="C", ln=True)
        pdf.set_font("helvetica", "", 8)

        folio_val = d.get("folio", "0000001")
        pdf.cell(0, 5, safe_str(f"FOLIO: {folio_val}"), align="C", ln=True)
        pdf.ln(4)

        def seccion_pdf(titulo):
            pdf.set_fill_color(220, 225, 230)
            pdf.set_font("helvetica", "B", 9)
            pdf.cell(0, 6, safe_str(f"  {titulo}"), fill=True, ln=True)
            pdf.ln(2)

        seccion_pdf("1. DATOS DEL EMISOR Y PERMISO DE DISTRIBUCIÓN")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(95, 5, safe_str(f"Empresa / Razón Social: {d.get('nombre_emisor', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"RFC Emisor: {d.get('rfc_emisor', '')}"), ln=1)
        pdf.cell(0, 5, safe_str(f"Permiso Distribución Gas LP: {d.get('num_permiso_sct', '')}"), ln=1)
        pdf.ln(3)

        seccion_pdf("2. DATOS DEL OPERADOR / CHOFER (FIGURA TRANSPORTE)")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(95, 5, safe_str(f"Chofer: {d.get('nombre_chofer', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"RFC Chofer: {d.get('rfc_chofer', '')}"), ln=1)
        pdf.cell(95, 5, safe_str(f"Tipo de Licencia: {d.get('tipo_licencia', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"Número de Licencia: {d.get('num_licencia', '')}"), ln=1)
        pdf.ln(3)

        seccion_pdf("3. DATOS DE LA UNIDAD Y SEGURO DE RESPONSABILIDAD")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(95, 5, safe_str(f"Unidad: {d.get('tipo_unidad', '')} - Eco: {d.get('eco_unidad', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"Placas: {d.get('placas', '')}"), ln=1)
        pdf.cell(95, 5, safe_str(f"Marca/Modelo: {d.get('marca_modelo', '')} (Cap: {d.get('capacidad', '')})"), ln=0)
        pdf.cell(95, 5, safe_str(f"Aseguradora: {d.get('aseguradora', '')} | Póliza: {d.get('num_poliza', '')}"), ln=1)
        pdf.ln(3)

        seccion_pdf("4. RUTA DE TRÁNSITO (ORIGEN Y DESTINO)")
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("ORIGEN:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(100, 5, safe_str(f"{d.get('nombre_origen', '')}"), ln=0)
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(12, 5, safe_str("RFC:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"{d.get('rfc_origen', '')}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(28, 5, safe_str("Fecha de Salida:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"{d.get('fecha_salida', '')}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("Dirección:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 5, safe_str(f"{d.get('dir_origen', '')}"))
        pdf.ln(2)

        seccion_pdf("5. DESTINO")
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("DESTINO:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(100, 5, safe_str(f"{d.get('nombre_destino', '')}"), ln=0)
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(12, 5, safe_str("RFC:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        rfc_dest_val = d.get("rfc_destino", "") if str(d.get("rfc_destino", "")).strip() else "S/N (Público General)"
        pdf.cell(0, 5, safe_str(f"{rfc_dest_val}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(28, 5, safe_str("Llegada Estimada:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"{d.get('fecha_llegada', '')}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("Dirección:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 5, safe_str(f"{d.get('dir_destino', '')}"))
        pdf.ln(3)

        seccion_pdf("6. DESCRIPCIÓN Y CLAVES DE LA MERCANCÍA")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"Producto: {d.get('desc_mercancia', '')} | Clave SAT: {d.get('clave_prod_sat', '')}"), ln=1)

        peso_val = d.get("peso_mercancia", "")
        if peso_val and peso_val != "N/A":
            pdf.cell(95, 5, safe_str(f"Cantidad: {d.get('cantidad_mercancia', '')} ({d.get('clave_unidad_sat', '')})"), ln=0)
            pdf.cell(95, 5, safe_str(f"Peso Total: {peso_val}"), ln=1)
        else:
            pdf.cell(0, 5, safe_str(f"Cantidad: {d.get('cantidad_mercancia', '')} ({d.get('clave_unidad_sat', '')})"), ln=1)

        pdf.ln(4)

        seccion_pdf("7. VALIDACIÓN Y VERIFICACIÓN OPERATIVA")
        enlace_qr = f"FOLIO:{folio_val}|EMPRESA:{razon_social}"
        qr_path = generar_qr_tempfile(enlace_qr)
        y_inicial = pdf.get_y()

        if qr_path and os.path.exists(qr_path):
            try:
                pdf.image(qr_path, x=15, y=y_inicial, w=38)
            except Exception:
                pass
            pdf.set_x(56)
            pdf.set_font("helvetica", "B", 8)
            pdf.cell(0, 4, safe_str(f"Folio: {folio_val}"), ln=1)
            pdf.set_x(56)
            pdf.set_font("helvetica", "", 7)
            pdf.cell(0, 4, safe_str("Estatus de Verificación: DOCUMENTO REGISTRADO"), ln=1)
            pdf.set_x(56)
            pdf.cell(0, 4, safe_str(f"Permiso Distribución Gas LP: {d.get('num_permiso_sct', '')}"), ln=1)
            pdf.set_x(56)
            pdf.multi_cell(0, 4, safe_str("Este documento ampara el traslado operado con las especificaciones técnicas requeridas."))

        y_actual = pdf.get_y()
        y_limite_qr = y_inicial + 40
        if y_actual < y_limite_qr:
            pdf.set_y(y_limite_qr)

        out = pdf.output(dest="S")
        if isinstance(out, str):
            return out.encode("latin1")
        return bytes(out)
    except Exception as e:
        pdf_err = FPDF()
        pdf_err.add_page()
        pdf_err.set_font("helvetica", "B", 12)
        pdf_err.cell(0, 10, safe_str(f"Error técnico PDF: {str(e)[:45]}"), ln=True)
        out_err = pdf_err.output(dest="S")
        if isinstance(out_err, str):
            return out_err.encode("latin1")
        return bytes(out_err)
    finally:
        if qr_path and os.path.exists(qr_path):
            try:
                os.remove(qr_path)
            except Exception:
                pass


# ================= SOLO INICIO DE SESIÓN AL ARRANCAR =================
if not st.session_state.auth_xaloztoc:
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] {display: none;}
            [data-testid="collapsedControl"] {display: none;}
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, col_login, _ = st.columns([1, 1.4, 1])
    with col_login:
        if RUTA_LOGO and os.path.exists(RUTA_LOGO):
            st.image(RUTA_LOGO, use_container_width=True)

        st.markdown("<h2 style='text-align: center; color: #004080;'>GAS XALOZTOC</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: gray;'>Inicio de Sesión - Carta Porte</p>", unsafe_allow_html=True)

        with st.form("form_login_xaloztoc"):
            pass_input = st.text_input("Contraseña de Acceso", type="password", placeholder="Ingresa la contraseña")
            entrar_btn = st.form_submit_button("Iniciar Sesión", type="primary", use_container_width=True)

        if entrar_btn:
            if pass_input == CONTRASENA_XALOZTOC:
                st.session_state.auth_xaloztoc = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta.")
    st.stop()


# ================= BARRA LATERAL (TRAS INICIAR SESIÓN) =================
with st.sidebar:
    if RUTA_LOGO and os.path.exists(RUTA_LOGO):
        st.image(RUTA_LOGO, width=120)
    st.markdown("### Menú Gas Xaloztoc")
    accion = st.radio(
        "Selecciona una opción:",
        ["Nueva Carta Porte", "Historial de Documentos", "Administrar Catálogo"],
    )
    st.markdown("---")
    if st.button("Cerrar Sesión", key="btn_cerrar_xaloztoc", use_container_width=True):
        st.session_state.auth_xaloztoc = False
        st.rerun()

ahora_mx = dt.datetime.now(ZoneInfo("America/Mexico_City"))
catalogo_activo = cargar_catalogo_supabase()

# ================= NUEVA CARTA PORTE =================
if accion == "Nueva Carta Porte":
    st.title("Gas Xaloztoc - Generador de Carta Porte")
    st.write("Captura los datos del emisor, operador, unidad, ruta y mercancía.")
    st.markdown("---")

    with st.container(border=True):
        st.subheader("1. Datos del Emisor y Permiso de Distribución")
        col_e1, col_e2 = st.columns(2)
        with col_e1:
            nombre_emisor = st.text_input("Razón Social / Empresa Emisora", value="GAS XALOZTOC")
        with col_e2:
            rfc_emisor = st.text_input("RFC del Emisor", placeholder="RFC de Gas Xaloztoc")
        num_permiso_sct = st.text_input("Permiso de Distribución de Gas LP", placeholder="Número de permiso")

    def_tipo_unidad_sat = "Autotanque (Pipa)"
    def_eco = ""
    def_placas = ""
    def_marca = ""
    def_capacidad_txt = "4,000 Lts"
    def_capacidad_num = 4000.0
    def_cant_20 = 0
    def_cant_30 = 0
    def_aseguradora = ""
    def_poliza = ""
    def_ruta = ""

    with st.container(border=True):
        st.subheader("2. Datos del Operador / Chofer (Figura Transporte)")
        if catalogo_activo:
            modo_chofer = st.radio(
                "Modo de Selección de Chofer:",
                ["Catálogo de Operadores", "Personalizado (Manual)"],
                horizontal=True,
            )
        else:
            modo_chofer = "Personalizado (Manual)"
            st.caption("Catálogo vacío por ahora: captura el operador aquí o agrégalo en 'Administrar Catálogo'.")

        if modo_chofer == "Catálogo de Operadores" and catalogo_activo:
            nombres_choferes = [c["nombre"] for c in catalogo_activo]
            chofer_seleccionado = st.selectbox("Seleccione al Chofer del Catálogo", options=nombres_choferes)
            datos_chofer = next((c for c in catalogo_activo if c["nombre"] == chofer_seleccionado), catalogo_activo[0])

            def_tipo_unidad_sat = datos_chofer.get("tipo_unidad_sat", "Autotanque (Pipa)")
            def_eco = datos_chofer.get("eco", "")
            def_placas = datos_chofer.get("placas", "")
            def_marca = datos_chofer.get("marca", "")
            def_capacidad_txt = datos_chofer.get("capacidad_txt", "4,000 Lts")
            def_capacidad_num = float(datos_chofer.get("capacidad_num", 4000.0))
            def_cant_20 = int(datos_chofer.get("cant_20", 0))
            def_cant_30 = int(datos_chofer.get("cant_30", 0))
            def_aseguradora = datos_chofer.get("aseguradora", "")
            def_poliza = datos_chofer.get("poliza", "")
            def_ruta = datos_chofer.get("ruta", "")

            col_c1, col_c2 = st.columns(2)
            with col_c1:
                nombre_chofer = st.text_input("Nombre Seleccionado", value=chofer_seleccionado, disabled=True)
                rfc_chofer = st.text_input("RFC del Chofer", value=datos_chofer.get("rfc", ""), disabled=True)
            with col_c2:
                tipo_licencia = st.text_input("Tipo de Licencia", value=datos_chofer.get("tipo", ""), disabled=True)
                num_licencia = st.text_input("Número de Licencia", value=datos_chofer.get("licencia", ""), disabled=True)
        else:
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                nombre_chofer = st.text_input("Nombre Completo del Chofer", placeholder="Nombre completo del chofer")
                rfc_chofer = st.text_input("RFC del Chofer", placeholder="XAXX010101000")
            with col_c2:
                tipo_licencia = st.selectbox("Tipo de Licencia", ["Federal", "Estatal", "Chofer / Vendedor"])
                num_licencia = st.text_input("Número de Licencia", placeholder="Número oficial de licencia")

    with st.container(border=True):
        st.subheader("3. Datos de la Unidad")
        col_u1, col_u2 = st.columns(2)
        with col_u1:
            if modo_chofer == "Catálogo de Operadores" and catalogo_activo:
                tipo_unidad = st.text_input("Tipo de Unidad", value=def_tipo_unidad_sat, disabled=True)
            else:
                tipo_unidad = st.selectbox("Tipo de Unidad", ["Autotanque (Pipa)", "Vehículo Repartidor (Cilindrera)"])
            eco_unidad = st.text_input("Número Económico", value=def_eco, placeholder="Ej. 01")
            placas = st.text_input("Placas", value=def_placas, placeholder="Ej. ABC123A")
        with col_u2:
            marca_modelo = st.text_input("Marca / Modelo", value=def_marca, placeholder="Ej. FREIGHTLINER")
            capacidad = st.text_input("Capacidad descriptiva de la unidad", value=def_capacidad_txt, placeholder="Ej. 4,000 Lts")

    with st.container(border=True):
        st.subheader("4. Póliza de Seguro")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            aseguradora = st.text_input("Compañía Aseguradora", value=def_aseguradora, placeholder="Ej. Qualitas")
        with col_s2:
            num_poliza = st.text_input("Número de Póliza", value=def_poliza, placeholder="Número de póliza")

    with st.container(border=True):
        st.subheader("5. Ruta de Tránsito (Origen y Destino)")
        col_origen, col_destino = st.columns(2)

        with col_origen:
            st.markdown("#### ORIGEN")
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                f_salida_date = st.date_input("Fecha de Salida", value=ahora_mx.date())
            with col_f2:
                hora_salida_str = st.text_input("Hora de Salida (HH:MM)", value="07:00")

            rfc_origen = st.text_input("RFC Salida / Planta", value=rfc_emisor, placeholder="RFC de origen")
            nombre_origen = st.text_input("Nombre / Empresa de Salida", value=nombre_emisor, placeholder="Planta o punto de salida")
            cp_origen = st.text_input("CP Origen", max_chars=5, placeholder="Ej. 91400")
            info_o = consultar_cp_mexico(cp_origen)

            col_o1, col_o2 = st.columns(2)
            with col_o1:
                colonia_origen = st.text_input("Colonia Origen", value=info_o["colonia"], placeholder="Colonia")
                municipio_origen = st.text_input("Municipio Origen", value=info_o["municipio"], placeholder="Municipio")
            with col_o2:
                estado_origen = st.text_input("Estado Origen", value=info_o["estado"], placeholder="Estado")
                pais_origen = st.text_input("País Origen", value=info_o["pais"])

            calle_origen = st.text_input("Calle y Número de Salida", placeholder="Calle, número o kilómetro")
            dir_origen_final = f"{calle_origen}, Col. {colonia_origen}, C.P. {cp_origen}, {municipio_origen}, {estado_origen}"

        with col_destino:
            st.markdown("#### DESTINO")
            tipo_modo_destino = st.radio(
                "Modalidad de Destino:",
                ["Varios Clientes (Ruta General / Zona Libre)", "Cliente Específico (C.P. / Domicilio)"],
                index=0,
            )

            col_f3, col_f4 = st.columns(2)
            with col_f3:
                f_llegada_date = st.date_input("Fecha Estimada Llegada", value=ahora_mx.date())
            with col_f4:
                hora_llegada_str = st.text_input("Hora Estimada Llegada (HH:MM)", value="18:00")

            if tipo_modo_destino == "Cliente Específico (C.P. / Domicilio)":
                rfc_destino = st.text_input("RFC Llegada / Cliente (Opcional)", placeholder="RFC de destino")
                nombre_destino = st.text_input("Nombre / Empresa de Llegada", placeholder="Cliente o destino")
                cp_destino = st.text_input("CP Destino", max_chars=5, placeholder="Ej. 90400")
                info_d = consultar_cp_mexico(cp_destino)

                col_d1, col_d2 = st.columns(2)
                with col_d1:
                    colonia_destino = st.text_input("Colonia Destino", value=info_d["colonia"], placeholder="Colonia")
                    municipio_destino = st.text_input("Municipio Destino", value=info_d["municipio"], placeholder="Municipio")
                with col_d2:
                    estado_destino = st.text_input("Estado Destino", value=info_d["estado"], placeholder="Estado")
                    pais_destino = st.text_input("País Destino", value=info_d["pais"])

                calle_destino = st.text_input("Calle y Número de Llegada", placeholder="Calle y número")
                dir_destino_final = f"{calle_destino}, Col. {colonia_destino}, C.P. {cp_destino}, {municipio_destino}, {estado_destino}"
            else:
                rfc_destino = ""
                nombre_destino = "Varios clientes"
                col_m_lib1, col_m_lib2 = st.columns(2)
                with col_m_lib1:
                    zona_libre_destino = st.text_input("Destinos / Zona de Reparto", value=def_ruta, placeholder="Zona o rutas de reparto")
                with col_m_lib2:
                    estado_libre_destino = st.text_input("Estado / Región", value="Tlaxcala", placeholder="Estado o región")
                dir_destino_final = f"{zona_libre_destino}, {estado_libre_destino}"

    with st.container(border=True):
        st.subheader("6. Descripción y Claves de la Mercancía")
        if tipo_unidad == "Autotanque (Pipa)":
            col_calc1, col_calc2 = st.columns(2)
            with col_calc1:
                capacidad_total_num = st.number_input("Capacidad Total de la Pipa (Litros)", min_value=0.0, value=def_capacidad_num, step=100.0)
            with col_calc2:
                porcentaje_llenado = st.number_input("Porcentaje de Llenado (%)", min_value=0.0, max_value=100.0, value=70.0, step=0.5)

            volumen_calculado_lts = capacidad_total_num * (porcentaje_llenado / 100.0)
            cantidad_texto = f"{volumen_calculado_lts:,.2f} Litros (Porcentaje: {porcentaje_llenado:.1f}%)"
            st.info(f"Resultado Automático Pipa: {cantidad_texto}")

            col_m1, col_m2 = st.columns(2)
            with col_m1:
                st.text_input("Cantidad Calculada", value=cantidad_texto, disabled=True)
                clave_unidad_sat = "LTR - Litros"
                peso_texto = "N/A"
            with col_m2:
                desc_mercancia = st.text_input("Descripción / Producto", value="Gas Licuado de Petróleo (Gas LP)")
                clave_prod_sat = st.text_input("Clave Producto", value="15111510 (Gas LP)")
        else:
            col_cil1, col_cil2 = st.columns(2)
            with col_cil1:
                cant_cil_20 = st.number_input("Cantidad de Cilindros de 20 KG", min_value=0, value=def_cant_20, step=1)
            with col_cil2:
                cant_cil_30 = st.number_input("Cantidad de Cilindros de 30 KG", min_value=0, value=def_cant_30, step=1)

            total_piezas = cant_cil_20 + cant_cil_30
            peso_neto_gas = (cant_cil_20 * 20.0) + (cant_cil_30 * 30.0)
            cantidad_texto = f"{total_piezas} Piezas ({cant_cil_20} de 20kg, {cant_cil_30} de 30kg)"
            st.info(f"Total Envases: {cantidad_texto} | Peso Neto de Gas: {peso_neto_gas:,.2f} KG")

            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.text_input("Cantidad Calculada", value=cantidad_texto, disabled=True)
                clave_unidad_sat = "H87 - Pieza"
            with col_m2:
                desc_mercancia = st.text_input("Descripción / Producto", value="Gas Licuado de Petróleo (Gas LP en Cilindros)")
                clave_prod_sat = st.text_input("Clave Producto", value="15111510 (Gas LP)")
            with col_m3:
                peso_texto = f"{peso_neto_gas:,.2f} KG"
                st.text_input("Peso Total Neto Gas", value=peso_texto, disabled=True)

    st.markdown("---")
    if st.button("Generar y Guardar Carta Porte", key="btn_generar_xaloztoc", type="primary", use_container_width=True):
        if not nombre_chofer or not num_poliza or not desc_mercancia:
            st.warning("Completa al menos el chofer, número de póliza y descripción de mercancía.")
        else:
            folio_generado = siguiente_folio_supabase()
            datos_carta = {
                "folio": folio_generado,
                "nombre_emisor": nombre_emisor,
                "rfc_emisor": rfc_emisor,
                "num_permiso_sct": num_permiso_sct,
                "nombre_chofer": nombre_chofer,
                "rfc_chofer": rfc_chofer,
                "tipo_licencia": tipo_licencia,
                "num_licencia": num_licencia,
                "tipo_unidad": tipo_unidad,
                "eco_unidad": eco_unidad or "S/N",
                "placas": placas,
                "marca_modelo": marca_modelo,
                "capacidad": capacidad,
                "aseguradora": aseguradora,
                "num_poliza": num_poliza,
                "rfc_origen": rfc_origen,
                "nombre_origen": nombre_origen,
                "fecha_salida": f"{f_salida_date.strftime('%d/%m/%Y')} {hora_salida_str}",
                "dir_origen": dir_origen_final,
                "rfc_destino": rfc_destino,
                "nombre_destino": nombre_destino,
                "fecha_llegada": f"{f_llegada_date.strftime('%d/%m/%Y')} {hora_llegada_str}",
                "dir_destino": dir_destino_final,
                "cantidad_mercancia": cantidad_texto,
                "clave_unidad_sat": clave_unidad_sat,
                "desc_mercancia": desc_mercancia,
                "clave_prod_sat": clave_prod_sat,
                "peso_mercancia": peso_texto,
            }
            guardada = guardar_carta_supabase(datos_carta)
            st.session_state.ultima_carta_xaloztoc = datos_carta
            if guardada:
                st.success(f"Carta Porte Folio {folio_generado} generada y guardada con éxito.")
            else:
                st.info(f"Carta Porte Folio {folio_generado} generada localmente.")

    if "ultima_carta_xaloztoc" in st.session_state:
        st.markdown("---")
        carta_actual = st.session_state.ultima_carta_xaloztoc
        folio_txt = carta_actual.get("folio", "0000001")
        chofer_txt = carta_actual.get("nombre_chofer", "OPERADOR")
        pdf_bytes = generar_pdf(carta_actual)
        st.download_button(
            label=f"Descargar Carta Porte #{folio_txt} - {chofer_txt}",
            data=pdf_bytes,
            file_name=f"Gas_Xaloztoc_Folio_{folio_txt}_{chofer_txt.replace(' ', '_')}.pdf",
            mime="application/pdf",
            key="dl_xaloztoc_actual",
            use_container_width=True,
        )

# ================= HISTORIAL =================
elif accion == "Historial de Documentos":
    st.title("Gas Xaloztoc - Historial de Cartas Generadas")

    if st.session_state.msg_historial_xaloztoc:
        st.success(st.session_state.msg_historial_xaloztoc)
        st.session_state.msg_historial_xaloztoc = None

    historial = cargar_historial_supabase()

    if not historial:
        st.info("No hay cartas porte registradas todavía.")
    else:
        for idx, carta in enumerate(historial):
            with st.container(border=True):
                c1, c2, c3 = st.columns([3, 3, 2])
                with c1:
                    st.write(f"**Folio:** {carta.get('folio', 'N/A')}")
                    st.write(f"**Unidad:** {carta.get('tipo_unidad', '')} ({carta.get('eco_unidad', '')})")
                with c2:
                    st.write(f"**Chofer:** {carta.get('nombre_chofer', '')}")
                    st.write(f"**Ruta:** {carta.get('nombre_origen', '')} -> {carta.get('dir_destino', '')}")
                with c3:
                    st.download_button(
                        label="Descargar PDF",
                        data=generar_pdf(carta),
                        file_name=f"Gas_Xaloztoc_Folio_{carta.get('folio', '0000001')}.pdf",
                        mime="application/pdf",
                        key=f"dl_hist_xal_{idx}",
                        use_container_width=True,
                    )
                    with st.expander("Eliminar"):
                        pwd_del = st.text_input("Contraseña", type="password", key=f"pwd_del_xal_{idx}")
                        if st.button("Confirmar Eliminación", key=f"btn_del_xal_{idx}", type="primary"):
                            if pwd_del == CONTRASENA_XALOZTOC:
                                folio_borrado = carta.get("folio", "N/A")
                                if eliminar_carta_supabase(carta.get("id"), folio_borrado):
                                    st.session_state.msg_historial_xaloztoc = f"Carta Porte Folio {folio_borrado} eliminada con éxito."
                                    st.rerun()
                            else:
                                st.error("Contraseña incorrecta.")

# ================= ADMINISTRAR CATÁLOGO =================
elif accion == "Administrar Catálogo":
    st.title("Gas Xaloztoc - Administración de Choferes y Unidades")

    if st.session_state.msg_catalogo_xaloztoc:
        st.success(st.session_state.msg_catalogo_xaloztoc)
        st.session_state.msg_catalogo_xaloztoc = None

    tab_nuevo, tab_editar = st.tabs(["Agregar Nuevo Operador", "Modificar / Eliminar Operador"])

    with tab_nuevo:
        c1, c2 = st.columns(2)
        with c1:
            n_nombre = st.text_input("Nombre Completo del Chofer", key="x_n_nom")
            n_rfc = st.text_input("RFC del Chofer", key="x_n_rfc")
        with c2:
            n_tipo_lic = st.selectbox("Tipo de Licencia", ["Estatal", "Federal"], key="x_n_tlic")
            n_num_lic = st.text_input("Número de Licencia", key="x_n_nlic")

        n_tipo_unidad = st.selectbox("Tipo de Unidad", ["Autotanque (Pipa)", "Vehículo Repartidor (Cilindrera)"], key="x_n_tuni")
        c3, c4 = st.columns(2)
        with c3:
            n_marca = st.text_input("Marca / Modelo", key="x_n_mar")
            n_eco = st.text_input("Número Económico", key="x_n_eco")
        with c4:
            n_placas = st.text_input("Placas", key="x_n_pla")

        if n_tipo_unidad == "Autotanque (Pipa)":
            n_litros = st.number_input("Capacidad Total (Litros)", min_value=0.0, value=4000.0, step=100.0, key="x_n_lit")
            n_cap_txt = f"{n_litros:,.0f} Lts"
            n_cap_num = float(n_litros)
            n_cant_20, n_cant_30 = 0, 0
        else:
            cc1, cc2 = st.columns(2)
            with cc1:
                n_cant_20 = st.number_input("Cilindros de 20 KG", min_value=0, value=0, step=1, key="x_n_c20")
            with cc2:
                n_cant_30 = st.number_input("Cilindros de 30 KG", min_value=0, value=0, step=1, key="x_n_c30")
            n_cap_txt = f"{n_cant_20} de 20 kg y {n_cant_30} de 30 kg"
            n_cap_num = 0.0

        c5, c6 = st.columns(2)
        with c5:
            n_aseg = st.text_input("Aseguradora", key="x_n_aseg")
            n_pol = st.text_input("Número de Póliza", key="x_n_pol")
        with c6:
            n_ruta = st.text_input("Zonas de Reparto / Ruta", key="x_n_rut")

        pwd_save = st.text_input("Contraseña de Autorización", type="password", key="x_pwd_save")
        if st.button("Guardar Operador", key="x_btn_save", type="primary", use_container_width=True):
            if pwd_save != CONTRASENA_XALOZTOC:
                st.error("Contraseña incorrecta.")
            elif not n_nombre.strip():
                st.warning("Ingresa el nombre del operador.")
            else:
                nombre_limpio = n_nombre.strip().upper()
                ok = guardar_chofer_supabase({
                    "nombre": nombre_limpio,
                    "rfc": n_rfc.strip().upper(),
                    "tipo": n_tipo_lic,
                    "licencia": n_num_lic.strip().upper(),
                    "tipo_unidad_sat": n_tipo_unidad,
                    "marca": n_marca.strip().upper(),
                    "eco": n_eco.strip().upper(),
                    "placas": n_placas.strip().upper(),
                    "capacidad_txt": n_cap_txt,
                    "capacidad_num": float(n_cap_num),
                    "cant_20": int(n_cant_20),
                    "cant_30": int(n_cant_30),
                    "aseguradora": n_aseg.strip().upper(),
                    "poliza": n_pol.strip().upper(),
                    "ruta": n_ruta.strip(),
                })
                if ok:
                    st.session_state.msg_catalogo_xaloztoc = f'Chofer "{nombre_limpio}" agregado con éxito.'
                    st.rerun()

    with tab_editar:
        if not catalogo_activo:
            st.info("No hay operadores registrados todavía.")
        else:
            nombres_ed = [c["nombre"] for c in catalogo_activo]
            sel_ed = st.selectbox("Selecciona operador", options=nombres_ed, key="x_sel_ed")
            datos_ed = next((c for c in catalogo_activo if c["nombre"] == sel_ed), None)

            if datos_ed:
                ec1, ec2 = st.columns(2)
                with ec1:
                    e_nombre = st.text_input("Nombre Completo", value=datos_ed.get("nombre", ""), key="x_e_nom")
                    e_rfc = st.text_input("RFC", value=datos_ed.get("rfc", ""), key="x_e_rfc")
                with ec2:
                    opciones_lic = ["Estatal", "Federal", "Chofer / Vendedor"]
                    lic_actual = datos_ed.get("tipo", "Estatal")
                    idx_lic = opciones_lic.index(lic_actual) if lic_actual in opciones_lic else 0
                    e_tipo_lic = st.selectbox("Tipo de Licencia", opciones_lic, index=idx_lic, key="x_e_tlic")
                    e_num_lic = st.text_input("Número de Licencia", value=datos_ed.get("licencia", ""), key="x_e_nlic")

                opciones_uni = ["Autotanque (Pipa)", "Vehículo Repartidor (Cilindrera)"]
                uni_actual = datos_ed.get("tipo_unidad_sat", "Autotanque (Pipa)")
                idx_uni = opciones_uni.index(uni_actual) if uni_actual in opciones_uni else 0
                e_tipo_unidad = st.selectbox("Tipo de Unidad", opciones_uni, index=idx_uni, key="x_e_tuni")

                ec3, ec4 = st.columns(2)
                with ec3:
                    e_marca = st.text_input("Marca / Modelo", value=datos_ed.get("marca", ""), key="x_e_mar")
                    e_eco = st.text_input("Número Económico", value=datos_ed.get("eco", ""), key="x_e_eco")
                with ec4:
                    e_placas = st.text_input("Placas", value=datos_ed.get("placas", ""), key="x_e_pla")

                if e_tipo_unidad == "Autotanque (Pipa)":
                    val_lit = float(datos_ed.get("capacidad_num") or 4000.0)
                    e_litros = st.number_input("Capacidad Total (Litros)", min_value=0.0, value=val_lit, step=100.0, key="x_e_lit")
                    e_cap_txt = f"{e_litros:,.0f} Lts"
                    e_cap_num = float(e_litros)
                    e_cant_20, e_cant_30 = 0, 0
                else:
                    ecc1, ecc2 = st.columns(2)
                    with ecc1:
                        e_cant_20 = st.number_input("Cilindros de 20 KG", min_value=0, value=int(datos_ed.get("cant_20") or 0), step=1, key="x_e_c20")
                    with ecc2:
                        e_cant_30 = st.number_input("Cilindros de 30 KG", min_value=0, value=int(datos_ed.get("cant_30") or 0), step=1, key="x_e_c30")
                    e_cap_txt = f"{e_cant_20} de 20 kg y {e_cant_30} de 30 kg"
                    e_cap_num = 0.0

                ec5, ec6 = st.columns(2)
                with ec5:
                    e_aseg = st.text_input("Aseguradora", value=datos_ed.get("aseguradora", ""), key="x_e_aseg")
                    e_pol = st.text_input("Número de Póliza", value=datos_ed.get("poliza", ""), key="x_e_pol")
                with ec6:
                    e_ruta = st.text_input("Zonas de Reparto / Ruta", value=datos_ed.get("ruta", ""), key="x_e_rut")

                pwd_ed = st.text_input("Contraseña de Autorización", type="password", key="x_pwd_ed")

                col_u_btn1, col_u_btn2 = st.columns(2)
                with col_u_btn1:
                    if st.button("Actualizar Operador", key="x_btn_upd", type="primary", use_container_width=True):
                        if pwd_ed != CONTRASENA_XALOZTOC:
                            st.error("Contraseña incorrecta.")
                        else:
                            nombre_editado = e_nombre.strip().upper()
                            ok = actualizar_chofer_supabase(datos_ed.get("id"), sel_ed, {
                                "nombre": nombre_editado,
                                "rfc": e_rfc.strip().upper(),
                                "tipo": e_tipo_lic,
                                "licencia": e_num_lic.strip().upper(),
                                "tipo_unidad_sat": e_tipo_unidad,
                                "marca": e_marca.strip().upper(),
                                "eco": e_eco.strip().upper(),
                                "placas": e_placas.strip().upper(),
                                "capacidad_txt": e_cap_txt,
                                "capacidad_num": float(e_cap_num),
                                "cant_20": int(e_cant_20),
                                "cant_30": int(e_cant_30),
                                "aseguradora": e_aseg.strip().upper(),
                                "poliza": e_pol.strip().upper(),
                                "ruta": e_ruta.strip(),
                            })
                            if ok:
                                st.session_state.msg_catalogo_xaloztoc = f'Chofer "{nombre_editado}" modificado con éxito.'
                                st.rerun()
                with col_u_btn2:
                    if st.button("Eliminar Operador", key="x_btn_del", type="secondary", use_container_width=True):
                        if pwd_ed != CONTRASENA_XALOZTOC:
                            st.error("Contraseña incorrecta.")
                        else:
                            ok = eliminar_chofer_supabase(datos_ed.get("id"), sel_ed)
                            if ok:
                                st.session_state.msg_catalogo_xaloztoc = f'Chofer "{sel_ed}" eliminado con éxito.'
                                st.rerun()
