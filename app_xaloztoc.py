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
# Cambia esta URL por la URL pública real de tu app en Streamlit Cloud cuando la tengas publicada
URL_BASE_APP = "https://gas-xaloztoc-cartaporte.streamlit.app"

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


def buscar_carta_por_folio(folio_buscado):
    folio_limpio = str(folio_buscado or "").strip()
    if not folio_limpio:
        return None
    if supabase is not None:
        try:
            resp = supabase.table(TABLA_CARTAS).select("*").eq("folio", folio_limpio).limit(1).execute()
            if resp.data and len(resp.data) > 0:
                return resp.data[0]
        except Exception:
            pass
    for item in st.session_state.historial_local_xaloztoc:
        if str(item.get("folio", "")).strip() == folio_limpio:
            return item
    return None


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


def construir_url_qr(folio_val):
    base = URL_BASE_APP.rstrip("/")
    return f"{base}/?folio={folio_val}"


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
        pdf.set_auto_page_break(auto=True, margin=16)
        pdf.add_page()

        verde_teal = (0, 128, 138)
        gris_linea = (175, 190, 195)
        gris_fila = (242, 245, 247)
        texto_oscuro = (30, 35, 40)
        texto_gris = (90, 100, 110)

        ahora_pdf = dt.datetime.now(ZoneInfo("America/Mexico_City")).strftime("%d/%m/%Y %H:%M:%S")

        folio_val = d.get("folio", "0000001")
        razon_social = d.get("nombre_emisor") or "GAS XALOZTOC"
        rfc_emisor = d.get("rfc_emisor") or ""
        regimen_emisor = d.get("regimen_emisor") or "601 - Rég. General de Ley Personas Morales"
        permiso_sct = d.get("num_permiso_sct") or ""
        cp_expedicion = (d.get("cp_origen") or "").strip() or "Por definir"

        chofer_nom = d.get("nombre_chofer") or ""
        chofer_rfc = d.get("rfc_chofer") or ""
        tipo_lic = d.get("tipo_licencia") or ""
        num_lic = d.get("num_licencia") or ""

        tipo_uni = d.get("tipo_unidad") or ""
        eco_uni = d.get("eco_unidad") or ""
        placas_uni = d.get("placas") or ""
        marca_uni = d.get("marca_modelo") or ""
        cap_uni = d.get("capacidad") or ""
        aseg_uni = d.get("aseguradora") or ""
        poliza_uni = d.get("num_poliza") or ""

        origen_nom = d.get("nombre_origen") or ""
        origen_rfc = d.get("rfc_origen") or ""
        origen_dir = d.get("dir_origen") or ""
        fecha_sal = d.get("fecha_salida") or ""
        dist_origen = d.get("dist_origen") or "0.0 km"

        destino_nom = d.get("nombre_destino") or ""
        destino_rfc = (d.get("rfc_destino") or "").strip()
        destino_dir = d.get("dir_destino") or ""
        fecha_lleg = d.get("fecha_llegada") or ""
        dist_destino = d.get("dist_destino") or "0.0 km"
        regimen_receptor = d.get("regimen_receptor") or "601 - General de Ley Personas Morales"
        uso_cfdi = d.get("uso_cfdi") or "S01 - Sin efectos fiscales"

        cant_merc = d.get("cantidad_mercancia") or ""
        unid_sat = d.get("clave_unidad_sat") or ""
        desc_merc = d.get("desc_mercancia") or ""
        prod_sat = d.get("clave_prod_sat") or ""
        peso_merc = d.get("peso_mercancia") or ""

        precio_unit = float(d.get("precio_unitario") or 0.0)
        subtotal_num = float(d.get("subtotal_num") or 0.0)
        iva_num = float(d.get("iva_num") or 0.0)
        total_num = float(d.get("total_num") or 0.0)
        valor_merc_txt = d.get("valor_mercancia") or f"${subtotal_num:,.2f}"

        metodo_pago = d.get("metodo_pago") or "PUE - Pago en una sola exhibición"
        forma_pago = d.get("forma_pago") or "03 - Transferencia electrónica de fondos"
        moneda_val = d.get("moneda") or "MXN"
        obs_extra = (d.get("observaciones") or "").strip()

        def linea_divisora(color=gris_linea, grosor=0.35):
            pdf.set_draw_color(*color)
            pdf.set_line_width(grosor)
            y = pdf.get_y()
            pdf.line(12, y, 198, y)

        def titulo_seccion(texto, margen_antes=9.5, margen_despues=5.5):
            pdf.ln(margen_antes)
            if pdf.get_y() + 26 > pdf.page_break_trigger:
                pdf.add_page()
                pdf.ln(2)
            pdf.set_font("helvetica", "B", 10.5)
            pdf.set_text_color(*texto_oscuro)
            pdf.cell(0, 7.5, safe_str(texto), align="C", ln=True)
            pdf.ln(1.5)
            linea_divisora(verde_teal, 0.45)
            pdf.ln(margen_despues)

        # ===== ENCABEZADO CON FECHA DE EXPEDICIÓN =====
        if RUTA_LOGO and os.path.exists(RUTA_LOGO):
            try:
                pdf.image(RUTA_LOGO, 14, 11, 34)
            except Exception:
                pass

        pdf.set_xy(52, 11)
        pdf.set_font("helvetica", "B", 16)
        pdf.set_text_color(*verde_teal)
        pdf.cell(54, 8, safe_str("Carta Porte"), ln=1)

        pdf.set_x(52)
        pdf.set_font("helvetica", "B", 8)
        pdf.set_text_color(*texto_oscuro)
        pdf.cell(54, 5, safe_str(razon_social.upper()), ln=1)

        x_enc = 104
        y_enc = 12
        cols_enc = [
            ("Folio:", folio_val, 17),
            ("Serie:", "-", 10),
            ("Fecha de Expedición:", ahora_pdf, 34),
            ("Lugar de Expedición:", cp_expedicion, 20),
            ("Tipo:", "Traslado", 13),
        ]
        x_cur = x_enc
        for lbl, val, w_c in cols_enc:
            pdf.set_xy(x_cur, y_enc)
            pdf.set_font("helvetica", "", 6.5)
            pdf.set_text_color(*texto_gris)
            pdf.multi_cell(w_c, 3.2, safe_str(lbl), align="L")

            pdf.set_xy(x_cur, y_enc + 7.5)
            pdf.set_font("helvetica", "B", 6.8)
            pdf.set_text_color(*texto_oscuro)
            pdf.multi_cell(w_c, 3.4, safe_str(val), align="L")
            x_cur += w_c

        pdf.set_y(35)
        linea_divisora(gris_linea, 0.3)
        pdf.ln(4.5)

        # ===== EMISOR Y RECEPTOR =====
        y_er = pdf.get_y()
        pdf.set_xy(12, y_er)
        pdf.set_font("helvetica", "B", 8.5)
        pdf.set_text_color(*verde_teal)
        pdf.cell(92, 5.5, safe_str("Datos Emisor:"), ln=1)

        pdf.set_x(12)
        pdf.set_font("helvetica", "B", 7.5)
        pdf.set_text_color(*texto_oscuro)
        pdf.multi_cell(92, 4.6, safe_str(f"{razon_social.upper()}\n{rfc_emisor}\n{origen_dir}"))
        pdf.ln(1)
        pdf.set_x(12)
        pdf.set_font("helvetica", "", 7.5)
        pdf.multi_cell(92, 4.6, safe_str(f"Régimen Fiscal: {regimen_emisor}\nPermiso / CSD: {permiso_sct}"))
        y_fin_izq = pdf.get_y()

        pdf.set_xy(108, y_er)
        pdf.set_font("helvetica", "B", 8.5)
        pdf.set_text_color(*verde_teal)
        pdf.cell(90, 5.5, safe_str("Datos Receptor:"), ln=1)

        pdf.set_x(108)
        pdf.set_font("helvetica", "B", 7.5)
        pdf.set_text_color(*texto_oscuro)
        pdf.multi_cell(90, 4.6, safe_str(f"{destino_nom.upper()}\n{destino_rfc}\n{destino_dir}"))
        pdf.ln(1)
        pdf.set_x(108)
        pdf.set_font("helvetica", "", 7.5)
        pdf.multi_cell(90, 4.6, safe_str(f"Régimen Fiscal: {regimen_receptor}\nUso CFDI: {uso_cfdi}"))
        y_fin_der = pdf.get_y()

        pdf.set_y(max(y_fin_izq, y_fin_der) + 4.5)
        linea_divisora(gris_linea, 0.3)
        pdf.ln(4.5)

        # ===== TABLA CONCEPTO =====
        anchos_c = [12, 18, 46, 18, 15, 22, 23, 32]
        headers_c = ["Cant.", "Artículo", "Descripción", "Clave SAT", "Ud. SAT", "Precio Unitario", "Impuestos", "Importe"]
        pdf.set_font("helvetica", "B", 7.5)
        pdf.set_text_color(*verde_teal)
        x_c = 12
        for h_txt, w_col in zip(headers_c, anchos_c):
            pdf.set_xy(x_c, pdf.get_y())
            pdf.cell(w_col, 6, safe_str(h_txt), align="C", ln=0)
            x_c += w_col
        pdf.ln(7)
        linea_divisora(gris_linea, 0.25)

        pdf.set_fill_color(*gris_fila)
        pdf.set_font("helvetica", "", 7.5)
        pdf.set_text_color(*texto_oscuro)
        y_fila = pdf.get_y() + 2
        pdf.rect(12, y_fila, 186, 14, style="F")

        valores_c = [
            "1",
            "GAS LP",
            f"{desc_merc} ({cant_merc})",
            prod_sat.split(" ")[0] if prod_sat else "15111510",
            unid_sat.split(" ")[0] if unid_sat else "LTR",
            f"${precio_unit:,.2f}",
            f"${iva_num:,.2f}",
            f"${subtotal_num:,.2f}",
        ]
        x_c = 12
        for val_txt, w_col in zip(valores_c, anchos_c):
            pdf.set_xy(x_c + 0.5, y_fila + 2.5)
            pdf.multi_cell(w_col - 1, 4.0, safe_str(val_txt), align="C")
            x_c += w_col

        pdf.set_y(y_fila + 16.5)
        linea_divisora(gris_linea, 0.25)
        pdf.ln(5)

        # ===== NOTA Y TOTALES =====
        y_tot = pdf.get_y()
        pdf.set_xy(12, y_tot)
        pdf.set_font("helvetica", "", 7.5)
        pdf.set_text_color(*texto_oscuro)
        pdf.multi_cell(
            120,
            4.8,
            safe_str(
                f"Nota:\n"
                f"Importe calculado: ${total_num:,.2f} {moneda_val}\n"
                f"Método de pago: {metodo_pago}\n"
                f"Forma de pago: {forma_pago}   Exportación: No aplica\n"
                f"Moneda: {moneda_val}   Tipo Cambio: $1.00   Cond. Pago: -\n"
                f"Complemento Carta Porte 2.0\n"
                f"Transporte Internacional: No"
            ),
        )
        y_fin_nota = pdf.get_y()

        pdf.set_xy(135, y_tot)
        pdf.set_font("helvetica", "", 8)
        for lbl_t, val_t in [
            ("Subtotal", f"${subtotal_num:,.2f}"),
            ("IVA Trasladado (16%)", f"${iva_num:,.2f}"),
            ("Total", f"${total_num:,.2f}"),
        ]:
            pdf.set_x(135)
            pdf.cell(35, 6.2, safe_str(lbl_t), align="R", ln=0)
            pdf.set_font("helvetica", "B" if lbl_t == "Total" else "", 9 if lbl_t == "Total" else 8)
            pdf.cell(28, 6.2, safe_str(val_t), align="R", ln=1)
            pdf.set_font("helvetica", "", 8)
        y_fin_totales = pdf.get_y()

        pdf.set_y(max(y_fin_nota, y_fin_totales) + 3)

        # ===== UBICACIONES =====
        titulo_seccion("Ubicaciones", margen_antes=7.0, margen_despues=6.0)
        pdf.set_font("helvetica", "B", 7.5)
        pdf.set_text_color(*texto_oscuro)
        pdf.cell(24, 5, safe_str("Tipo Ubicación"), ln=0)
        pdf.cell(56, 5, safe_str("ID Ubicación"), ln=0)
        pdf.cell(42, 5, safe_str("RFC Remitente Dest."), ln=0)
        pdf.cell(64, 5, safe_str("Nombre Remitente Dest."), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(24, 5.5, safe_str("Origen"), ln=0)
        pdf.cell(56, 5.5, safe_str(origen_dir[:40]), ln=0)
        pdf.cell(42, 5.5, safe_str(origen_rfc), ln=0)
        pdf.cell(64, 5.5, safe_str(origen_nom), ln=1)
        pdf.ln(1.5)

        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(38, 5, safe_str("Fecha/Hora Salida/Llegada"), ln=0)
        pdf.cell(42, 5, safe_str("Distancia Recorrida"), ln=0)
        pdf.cell(106, 5, safe_str("Domicilio"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(38, 5.5, safe_str(fecha_sal), ln=0)
        pdf.cell(42, 5.5, safe_str(dist_origen), ln=0)
        pdf.cell(106, 5.5, safe_str(origen_dir), ln=1)

        pdf.ln(5)
        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(24, 5, safe_str("Tipo Ubicación"), ln=0)
        pdf.cell(56, 5, safe_str("ID Ubicación"), ln=0)
        pdf.cell(42, 5, safe_str("RFC Remitente Dest."), ln=0)
        pdf.cell(64, 5, safe_str("Nombre Remitente Dest."), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(24, 5.5, safe_str("Destino"), ln=0)
        pdf.cell(56, 5.5, safe_str(destino_dir[:40]), ln=0)
        pdf.cell(42, 5.5, safe_str(destino_rfc), ln=0)
        pdf.cell(64, 5.5, safe_str(destino_nom), ln=1)
        pdf.ln(1.5)

        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(38, 5, safe_str("Fecha/Hora Salida/Llegada"), ln=0)
        pdf.cell(42, 5, safe_str("Distancia Recorrida"), ln=0)
        pdf.cell(106, 5, safe_str("Domicilio"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(38, 5.5, safe_str(fecha_lleg), ln=0)
        pdf.cell(42, 5.5, safe_str(dist_destino), ln=0)
        pdf.cell(106, 5.5, safe_str(destino_dir), ln=1)

        # ===== MERCANCÍAS =====
        titulo_seccion("Mercancías")
        peso_bruto_txt = peso_merc if peso_merc and peso_merc != "N/A" else cant_merc
        clave_unid_limpia = unid_sat.split(" ")[0] if unid_sat else ("LTR" if "Autotanque" in tipo_uni else "H87")

        y_m1 = pdf.get_y()
        pdf.set_font("helvetica", "B", 7.5)
        pdf.set_xy(12, y_m1)
        pdf.cell(74, 5, safe_str("Peso Bruto Total"), ln=0)
        pdf.cell(42, 5, safe_str("Unidad Peso"), ln=0)
        pdf.cell(70, 5, safe_str("Núm. Mercancias"), ln=1)

        y_m1_val = pdf.get_y()
        pdf.set_font("helvetica", "", 7.5)
        pdf.set_xy(12, y_m1_val)
        pdf.multi_cell(72, 4.2, safe_str(peso_bruto_txt))
        y_m1_end = pdf.get_y()

        pdf.set_xy(86, y_m1_val)
        pdf.cell(42, 5, safe_str("LTR" if "Autotanque" in tipo_uni else "KGM"), ln=0)
        pdf.cell(70, 5, safe_str("1"), ln=1)

        pdf.set_y(max(y_m1_end, y_m1_val + 5) + 4)

        y_m2 = pdf.get_y()
        pdf.set_font("helvetica", "B", 7.5)
        pdf.set_xy(12, y_m2)
        pdf.cell(44, 5, safe_str("Descripcion"), ln=0)
        pdf.cell(56, 5, safe_str("Cantidad"), ln=0)
        pdf.cell(24, 5, safe_str("Clave Unidad"), ln=0)
        pdf.cell(34, 5, safe_str("Material Peligroso"), ln=0)
        pdf.cell(28, 5, safe_str("Clave Material"), ln=1)

        y_m2_val = pdf.get_y()
        pdf.set_font("helvetica", "", 7.5)
        pdf.set_xy(12, y_m2_val)
        pdf.multi_cell(42, 4.2, safe_str(desc_merc))
        y_end_d = pdf.get_y()

        pdf.set_xy(56, y_m2_val)
        pdf.multi_cell(54, 4.2, safe_str(cant_merc))
        y_end_c = pdf.get_y()

        pdf.set_xy(112, y_m2_val)
        pdf.cell(24, 5, safe_str(clave_unid_limpia), ln=0)
        pdf.cell(34, 5, safe_str("Sí"), ln=0)
        pdf.cell(28, 5, safe_str("1075"), ln=1)

        pdf.set_y(max(y_end_d, y_end_c, y_m2_val + 5) + 4)

        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(55, 5, safe_str("Peso en KG"), ln=0)
        pdf.cell(131, 5, safe_str("Valor Mercancia"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(55, 5.5, safe_str(peso_merc if peso_merc and peso_merc != "N/A" else "-"), ln=0)
        pdf.cell(131, 5.5, safe_str(valor_merc_txt), ln=1)

        # ===== AUTOTRANSPORTE FEDERAL =====
        titulo_seccion("Autotransporte Federal")
        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(45, 5, safe_str("Tipo Permiso SCT"), ln=0)
        pdf.cell(141, 5, safe_str("Núm. Permiso SCT"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(45, 5.5, safe_str("TPAF01" if "Autotanque" in tipo_uni else "TPXX00"), ln=0)
        pdf.cell(141, 5.5, safe_str(permiso_sct), ln=1)
        pdf.ln(2.5)

        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(34, 5, safe_str("Identificación Vehicular"), ln=0)
        pdf.cell(44, 5, safe_str("Configuración Vehicular"), ln=0)
        pdf.cell(36, 5, safe_str("Placa VM"), ln=0)
        pdf.cell(72, 5, safe_str("Marca / Modelo / Eco"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(34, 5.5, safe_str(""), ln=0)
        pdf.cell(44, 5.5, safe_str(tipo_uni), ln=0)
        pdf.cell(36, 5.5, safe_str(placas_uni), ln=0)
        pdf.cell(72, 5.5, safe_str(f"{marca_uni} | Eco: {eco_uni} | Cap: {cap_uni}"), ln=1)
        pdf.ln(2.5)

        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(34, 5, safe_str("Seguros"), ln=0)
        pdf.cell(44, 5, safe_str("Aseg. Responsabilidad Civil"), ln=0)
        pdf.cell(36, 5, safe_str("Póliza Resp. Civil"), ln=0)
        pdf.cell(38, 5, safe_str("Aseg. Medio Ambiente"), ln=0)
        pdf.cell(34, 5, safe_str("Póliza Medio Ambiente"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(34, 5.5, safe_str(""), ln=0)
        pdf.cell(44, 5.5, safe_str(aseg_uni), ln=0)
        pdf.cell(36, 5.5, safe_str(poliza_uni), ln=0)
        pdf.cell(38, 5.5, safe_str(aseg_uni), ln=0)
        pdf.cell(34, 5.5, safe_str(poliza_uni), ln=1)

        # ===== FIGURA TRANSPORTE =====
        titulo_seccion("Figura Transporte - Tipos Figura")
        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(28, 5, safe_str("Tipo Figura"), ln=0)
        pdf.cell(42, 5, safe_str("RFC Figura"), ln=0)
        pdf.cell(42, 5, safe_str("Núm. Licencia"), ln=0)
        pdf.cell(74, 5, safe_str("Nombre Figura"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(28, 5.5, safe_str(f"01 ({tipo_lic})"), ln=0)
        pdf.cell(42, 5.5, safe_str(chofer_rfc), ln=0)
        pdf.cell(42, 5.5, safe_str(num_lic), ln=0)
        pdf.cell(74, 5.5, safe_str(chofer_nom), ln=1)

        # ===== OBSERVACIONES =====
        titulo_seccion("OBSERVACIONES")
        texto_obs = (
            f"FOLIO: {folio_val} | UNIDAD: {tipo_uni} ({eco_uni}) | PLACAS: {placas_uni}\n"
            f"OPERADOR: {chofer_nom} | LICENCIA: {num_lic}\n"
            f"CARGA: {cant_merc} | TOTAL: ${total_num:,.2f} {moneda_val}"
        )
        if obs_extra:
            texto_obs += f"\nNOTAS: {obs_extra}"

        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(186, 5.2, safe_str(texto_obs))
        pdf.ln(6)
        linea_divisora(verde_teal, 0.45)
        pdf.ln(5)

        # ===== PIE CON QR EN EL HUECO IZQUIERDO =====
        enlace_qr = construir_url_qr(folio_val)
        qr_path = generar_qr_tempfile(enlace_qr)
        y_pie = pdf.get_y()
        if y_pie + 46 > pdf.page_break_trigger:
            pdf.add_page()
            y_pie = pdf.get_y()

        if qr_path and os.path.exists(qr_path):
            try:
                pdf.image(qr_path, x=14, y=y_pie, w=34)
            except Exception:
                pass

        pdf.set_xy(52, y_pie + 1.5)
        pdf.set_font("helvetica", "", 7.5)
        pdf.set_text_color(*texto_oscuro)
        pdf.multi_cell(
            144,
            4.5,
            safe_str(
                "Este documento es una representación impresa de Carta Porte.\n"
                f"Folio: {folio_val}\n"
                f"Empresa: {razon_social}\n"
                "Estatus de Verificación: DOCUMENTO REGISTRADO"
            ),
        )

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


def renderizar_factura_qr(carta):
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] {display: none;}
            [data-testid="collapsedControl"] {display: none;}
            .doc-card {
                border: 1px solid #d5dfe3;
                border-top: 4px solid #00808a;
                border-radius: 6px;
                padding: 20px;
                background-color: #ffffff;
                color: #1e2328;
            }
            .doc-title {
                color: #00808a;
                font-size: 26px;
                font-weight: 700;
                margin-bottom: 2px;
            }
            .doc-sub {
                color: #5a646e;
                font-size: 13px;
                margin-bottom: 12px;
            }
            .doc-sec {
                text-align: center;
                font-weight: 700;
                font-size: 16px;
                color: #1e2328;
                border-bottom: 1.5px solid #00808a;
                padding: 14px 0 6px 0;
                margin: 18px 0 12px 0;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    folio_v = carta.get("folio", "0000001")
    emisor_v = (carta.get("nombre_emisor") or "GAS XALOZTOC").upper()
    rfc_emisor_v = carta.get("rfc_emisor") or ""
    reg_emisor_v = carta.get("regimen_emisor") or "601 - Rég. General de Ley Personas Morales"
    permiso_v = carta.get("num_permiso_sct") or ""
    cp_exp_v = (carta.get("cp_origen") or "").strip() or "Por definir"

    receptor_v = (carta.get("nombre_destino") or "").upper()
    rfc_rec_v = carta.get("rfc_destino") or ""
    dir_rec_v = carta.get("dir_destino") or ""
    reg_rec_v = carta.get("regimen_receptor") or "601 - General de Ley Personas Morales"
    uso_cfdi_v = carta.get("uso_cfdi") or "S01 - Sin efectos fiscales"

    dir_orig_v = carta.get("dir_origen") or ""
    rfc_orig_v = carta.get("rfc_origen") or ""
    nom_orig_v = carta.get("nombre_origen") or ""
    f_sal_v = carta.get("fecha_salida") or ""
    f_lleg_v = carta.get("fecha_llegada") or ""
    dist_orig_v = carta.get("dist_origen") or "0.0 km"
    dist_dest_v = carta.get("dist_destino") or "0.0 km"

    cant_v = carta.get("cantidad_mercancia") or ""
    desc_v = carta.get("desc_mercancia") or ""
    prod_sat_v = (carta.get("clave_prod_sat") or "15111510").split(" ")[0]
    unid_sat_v = (carta.get("clave_unidad_sat") or "LTR").split(" ")[0]
    peso_v = carta.get("peso_mercancia") or "-"

    precio_u_v = float(carta.get("precio_unitario") or 0.0)
    sub_v = float(carta.get("subtotal_num") or 0.0)
    iva_v = float(carta.get("iva_num") or 0.0)
    tot_v = float(carta.get("total_num") or 0.0)
    moneda_v = carta.get("moneda") or "MXN"
    met_pago_v = carta.get("metodo_pago") or "PUE - Pago en una sola exhibición"
    for_pago_v = carta.get("forma_pago") or "03 - Transferencia electrónica de fondos"

    tipo_u_v = carta.get("tipo_unidad") or ""
    eco_u_v = carta.get("eco_unidad") or ""
    pla_u_v = carta.get("placas") or ""
    mar_u_v = carta.get("marca_modelo") or ""
    cap_u_v = carta.get("capacidad") or ""
    aseg_u_v = carta.get("aseguradora") or ""
    pol_u_v = carta.get("num_poliza") or ""

    chofer_v = carta.get("nombre_chofer") or ""
    rfc_chofer_v = carta.get("rfc_chofer") or ""
    t_lic_v = carta.get("tipo_licencia") or ""
    n_lic_v = carta.get("num_licencia") or ""
    obs_v = (carta.get("observaciones") or "").strip()

    with st.container(border=True):
        c_top1, c_top2 = st.columns([2, 3])
        with c_top1:
            if RUTA_LOGO and os.path.exists(RUTA_LOGO):
                st.image(RUTA_LOGO, width=140)
            st.markdown(f"<div class='doc-title'>Carta Porte</div><div class='doc-sub'>{emisor_v}</div>", unsafe_allow_html=True)
        with c_top2:
            st.write(f"**Folio:** {folio_v}  |  **Serie:** -  |  **Tipo:** Traslado")
            st.write(f"**Lugar de Expedición:** {cp_exp_v}")
            st.write(f"**Estatus:** Documento Registrado")

        st.markdown("---")
        c_er1, c_er2 = st.columns(2)
        with c_er1:
            st.markdown("#### Datos Emisor")
            st.write(f"**{emisor_v}**")
            st.write(f"RFC: {rfc_emisor_v}")
            st.write(f"Domicilio origen: {dir_orig_v}")
            st.write(f"Régimen Fiscal: {reg_emisor_v}")
            st.write(f"Permiso / CSD: {permiso_v}")
        with c_er2:
            st.markdown("#### Datos Receptor")
            st.write(f"**{receptor_v}**")
            st.write(f"RFC: {rfc_rec_v}")
            st.write(f"Domicilio destino: {dir_rec_v}")
            st.write(f"Régimen Fiscal: {reg_rec_v}")
            st.write(f"Uso CFDI: {uso_cfdi_v}")

        st.markdown("<div class='doc-sec'>Concepto y Totales</div>", unsafe_allow_html=True)
        st.table([{
            "Cant.": "1",
            "Artículo": "GAS LP",
            "Descripción": f"{desc_v} ({cant_v})",
            "Clave SAT": prod_sat_v,
            "Ud. SAT": unid_sat_v,
            "Precio Unitario": f"${precio_u_v:,.2f}",
            "Impuestos": f"${iva_v:,.2f}",
            "Importe": f"${sub_v:,.2f}",
        }])

        c_nt1, c_nt2 = st.columns([3, 2])
        with c_nt1:
            st.write(f"**Método de pago:** {met_pago_v}")
            st.write(f"**Forma de pago:** {for_pago_v}")
            st.write(f"**Moneda:** {moneda_v}  |  **Tipo Cambio:** $1.00  |  **Complemento:** Carta Porte 2.0")
        with c_nt2:
            st.write(f"**Subtotal:** ${sub_v:,.2f}")
            st.write(f"**IVA Trasladado (16%):** ${iva_v:,.2f}")
            st.write(f"**Total:** ${tot_v:,.2f} {moneda_v}")

        st.markdown("<div class='doc-sec'>Ubicaciones</div>", unsafe_allow_html=True)
        c_ub1, c_ub2 = st.columns(2)
        with c_ub1:
            st.write("**Origen**")
            st.write(f"Remitente: {nom_orig_v} ({rfc_orig_v})")
            st.write(f"Salida: {f_sal_v}  |  Distancia: {dist_orig_v}")
            st.write(f"Domicilio: {dir_orig_v}")
        with c_ub2:
            st.write("**Destino**")
            st.write(f"Destinatario: {receptor_v} ({rfc_rec_v})")
            st.write(f"Llegada estimada: {f_lleg_v}  |  Distancia: {dist_dest_v}")
            st.write(f"Domicilio: {dir_rec_v}")

        st.markdown("<div class='doc-sec'>Mercancías y Autotransporte</div>", unsafe_allow_html=True)
        c_ma1, c_ma2 = st.columns(2)
        with c_ma1:
            st.write(f"**Descripción:** {desc_v}")
            st.write(f"**Cantidad:** {cant_v}")
            st.write(f"**Peso KG:** {peso_v}  |  **Material Peligroso:** Sí (Clave 1075)")
            st.write(f"**Valor Mercancía:** ${sub_v:,.2f}")
        with c_ma2:
            st.write(f"**Unidad:** {tipo_u_v} — Eco {eco_u_v} — Placas {pla_u_v}")
            st.write(f"**Marca / Modelo / Cap.:** {mar_u_v} | {cap_u_v}")
            st.write(f"**Permiso SCT:** {permiso_v}")
            st.write(f"**Seguro:** {aseg_u_v} — Póliza {pol_u_v}")

        st.markdown("<div class='doc-sec'>Figura Transporte y Observaciones</div>", unsafe_allow_html=True)
        st.write(f"**Operador:** {chofer_v}  |  **RFC:** {rfc_chofer_v}  |  **Licencia:** {t_lic_v} ({n_lic_v})")
        st.write(f"**Carga:** {cant_v}  |  **Total:** ${tot_v:,.2f} {moneda_v}")
        if obs_v:
            st.write(f"**Observaciones:** {obs_v}")

        st.markdown("---")
        st.download_button(
            label=f"Descargar PDF Folio #{folio_v}",
            data=generar_pdf(carta),
            file_name=f"Gas_Xaloztoc_Folio_{folio_v}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )


# ================= CONSULTA PÚBLICA DESDE QR (?folio=...) =================
folio_query = st.query_params.get("folio")
if folio_query:
    carta_qr = buscar_carta_por_folio(folio_query)
    if carta_qr:
        renderizar_factura_qr(carta_qr)
    else:
        st.warning(f"No se encontró ninguna Carta Porte con el folio {folio_query}.")
        if st.button("Ir al inicio de sesión"):
            st.query_params.clear()
            st.rerun()
    st.stop()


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
            rfc_emisor = st.text_input("RFC del Emisor", placeholder="RFC de Gas Xaloztoc")
        with col_e2:
            num_permiso_sct = st.text_input("Permiso de Distribución de Gas LP", placeholder="Número de permiso")
            regimen_emisor = st.text_input("Régimen Fiscal Emisor", value="601 - Rég. General de Ley Personas Morales")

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
                rfc_chofer = st.text_input("RFC del Chofer", placeholder="RFC del operador")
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

            col_o_top1, col_o_top2 = st.columns(2)
            with col_o_top1:
                rfc_origen = st.text_input("RFC Salida / Planta", value=rfc_emisor, placeholder="RFC de origen")
            with col_o_top2:
                dist_origen_num = st.number_input("Distancia Recorrida Origen (km)", min_value=0.0, value=0.0, step=1.0)

            nombre_origen = st.text_input("Nombre / Empresa de Salida", value=nombre_emisor, placeholder="Planta o punto de salida")
            cp_origen = st.text_input("CP Origen", max_chars=5, placeholder="C.P. de planta o salida")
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

            dist_destino_num = st.number_input("Distancia Recorrida Destino (km)", min_value=0.0, value=0.0, step=1.0)

            if tipo_modo_destino == "Cliente Específico (C.P. / Domicilio)":
                rfc_destino = st.text_input("RFC Llegada / Cliente", placeholder="RFC del receptor o destino")
                nombre_destino = st.text_input("Nombre / Empresa de Llegada", placeholder="Cliente o destino")
                cp_destino = st.text_input("CP Destino", max_chars=5, placeholder="C.P. destino")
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
                rfc_destino = st.text_input("RFC Receptor / Destino (Opcional)", placeholder="RFC si aplica")
                nombre_destino = st.text_input("Nombre / Destino", value="Varios clientes", placeholder="Destino o ruta")
                col_m_lib1, col_m_lib2 = st.columns(2)
                with col_m_lib1:
                    zona_libre_destino = st.text_input("Destinos / Zona de Reparto", value=def_ruta, placeholder="Zona o rutas de reparto")
                with col_m_lib2:
                    estado_libre_destino = st.text_input("Estado / Región", placeholder="Estado o región de reparto")
                dir_destino_final = f"{zona_libre_destino}, {estado_libre_destino}".strip(", ")

            col_r1, col_r2 = st.columns(2)
            with col_r1:
                regimen_receptor = st.text_input("Régimen Fiscal Receptor", value="601 - General de Ley Personas Morales")
            with col_r2:
                uso_cfdi = st.text_input("Uso CFDI", value="S01 - Sin efectos fiscales")

    with st.container(border=True):
        st.subheader("6. Descripción, Precio y Claves de la Mercancía")
        if tipo_unidad == "Autotanque (Pipa)":
            col_calc1, col_calc2, col_calc3 = st.columns(3)
            with col_calc1:
                capacidad_total_num = st.number_input("Capacidad Total de la Pipa (Litros)", min_value=0.0, value=def_capacidad_num, step=100.0)
            with col_calc2:
                porcentaje_llenado = st.number_input("Porcentaje de Llenado (%)", min_value=0.0, max_value=100.0, value=70.0, step=0.5)
            with col_calc3:
                precio_unitario_gas = st.number_input("Precio del Gas por Litro ($ MXN)", min_value=0.0, value=0.0, step=0.10, format="%.2f")

            volumen_calculado_lts = capacidad_total_num * (porcentaje_llenado / 100.0)
            cantidad_texto = f"{volumen_calculado_lts:,.2f} Litros (Porcentaje: {porcentaje_llenado:.1f}%)"
            subtotal_calculado = volumen_calculado_lts * precio_unitario_gas
            iva_calculado = subtotal_calculado * 0.16
            total_calculado = subtotal_calculado + iva_calculado

            st.info(
                f"Volumen: {cantidad_texto} | Subtotal: ${subtotal_calculado:,.2f} | "
                f"IVA (16%): ${iva_calculado:,.2f} | Total: ${total_calculado:,.2f}"
            )

            col_m1, col_m2 = st.columns(2)
            with col_m1:
                st.text_input("Cantidad Calculada", value=cantidad_texto, disabled=True)
                clave_unidad_sat = "LTR - Litros"
                peso_texto = "N/A"
            with col_m2:
                desc_mercancia = st.text_input("Descripción / Producto", value="Gas Licuado de Petróleo (Gas LP)")
                clave_prod_sat = st.text_input("Clave Producto", value="15111510 (Gas LP)")
        else:
            col_cil1, col_cil2, col_cil3 = st.columns(3)
            with col_cil1:
                cant_cil_20 = st.number_input("Cantidad de Cilindros de 20 KG", min_value=0, value=def_cant_20, step=1)
            with col_cil2:
                cant_cil_30 = st.number_input("Cantidad de Cilindros de 30 KG", min_value=0, value=def_cant_30, step=1)
            with col_cil3:
                precio_unitario_gas = st.number_input("Precio del Gas por KG ($ MXN)", min_value=0.0, value=0.0, step=0.10, format="%.2f")

            total_piezas = cant_cil_20 + cant_cil_30
            peso_neto_gas = (cant_cil_20 * 20.0) + (cant_cil_30 * 30.0)
            cantidad_texto = f"{total_piezas} Piezas ({cant_cil_20} de 20kg, {cant_cil_30} de 30kg)"
            subtotal_calculado = peso_neto_gas * precio_unitario_gas
            iva_calculado = subtotal_calculado * 0.16
            total_calculado = subtotal_calculado + iva_calculado

            st.info(
                f"Envases: {cantidad_texto} | Peso Neto: {peso_neto_gas:,.2f} KG | "
                f"Subtotal: ${subtotal_calculado:,.2f} | IVA (16%): ${iva_calculado:,.2f} | Total: ${total_calculado:,.2f}"
            )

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

        col_p1, col_p2, col_p3 = st.columns(3)
        with col_p1:
            metodo_pago = st.text_input("Método de Pago", value="PUE - Pago en una sola exhibición")
        with col_p2:
            forma_pago = st.text_input("Forma de Pago", value="03 - Transferencia electrónica de fondos")
        with col_p3:
            moneda_input = st.text_input("Moneda", value="MXN")

        observaciones_extra = st.text_input("Observaciones Adicionales (Opcional)", placeholder="Ej. Sellos, ayudante o indicaciones de entrega")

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
                "regimen_emisor": regimen_emisor,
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
                "cp_origen": cp_origen,
                "fecha_salida": f"{f_salida_date.strftime('%d/%m/%Y')} {hora_salida_str}",
                "dist_origen": f"{dist_origen_num:,.1f} km",
                "dir_origen": dir_origen_final,
                "rfc_destino": rfc_destino,
                "nombre_destino": nombre_destino,
                "fecha_llegada": f"{f_llegada_date.strftime('%d/%m/%Y')} {hora_llegada_str}",
                "dist_destino": f"{dist_destino_num:,.1f} km",
                "dir_destino": dir_destino_final,
                "regimen_receptor": regimen_receptor,
                "uso_cfdi": uso_cfdi,
                "cantidad_mercancia": cantidad_texto,
                "clave_unidad_sat": clave_unidad_sat,
                "desc_mercancia": desc_mercancia,
                "clave_prod_sat": clave_prod_sat,
                "peso_mercancia": peso_texto,
                "precio_unitario": float(precio_unitario_gas),
                "subtotal_num": float(subtotal_calculado),
                "iva_num": float(iva_calculado),
                "total_num": float(total_calculado),
                "valor_mercancia": f"${subtotal_calculado:,.2f}",
                "metodo_pago": metodo_pago,
                "forma_pago": forma_pago,
                "moneda": moneda_input,
                "observaciones": observaciones_extra,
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
