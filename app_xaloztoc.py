import datetime as dt
import os
import tempfile
from zoneinfo import ZoneInfo
from fpdf import FPDF
import qrcode


def safe_str(val):
    if val is None:
        return ""
    texto = str(val).replace("–", "-").replace("—", "-")
    return texto.encode("latin-1", "replace").decode("latin-1")


def generar_qr_tempfile(contenido):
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


def generar_factura_pdf(d, url_qr_pdf, ruta_logo=None):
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
        razon_social = (d.get("nombre_emisor") or "GAS XALOZTOC").upper()
        rfc_emisor = (d.get("rfc_emisor") or "").upper()
        regimen_emisor = d.get("regimen_emisor") or "601 - Rég. General de Ley Personas Morales"
        permiso_sct = d.get("num_permiso_sct") or ""
        cp_expedicion = (d.get("cp_origen") or "").strip() or "Por definir"

        receptor_nom = (d.get("nombre_destino") or "").upper()
        receptor_rfc = (d.get("rfc_destino") or "").strip().upper()
        receptor_dir = d.get("dir_destino") or ""
        regimen_receptor = d.get("regimen_receptor") or "601 - General de Ley Personas Morales"
        uso_cfdi = d.get("uso_cfdi") or "S01 - Sin efectos fiscales"

        origen_nom = d.get("nombre_origen") or razon_social
        origen_rfc = (d.get("rfc_origen") or rfc_emisor).upper()
        origen_dir = d.get("dir_origen") or ""
        fecha_sal = d.get("fecha_salida") or ""
        fecha_lleg = d.get("fecha_llegada") or ""
        dist_origen = d.get("dist_origen") or "0.0 km"
        dist_destino = d.get("dist_destino") or "0.0 km"

        cant_merc = d.get("cantidad_mercancia") or ""
        desc_merc = d.get("desc_mercancia") or "Gas Licuado de Petróleo (Gas LP)"
        prod_sat = (d.get("clave_prod_sat") or "15111510").split(" ")[0]
        unid_sat = (d.get("clave_unidad_sat") or "LTR").split(" ")[0]
        peso_merc = d.get("peso_mercancia") or "-"

        precio_unit = float(d.get("precio_unitario") or 0.0)
        subtotal_num = float(d.get("subtotal_num") or 0.0)
        iva_num = float(d.get("iva_num") or 0.0)
        total_num = float(d.get("total_num") or 0.0)
        moneda_val = d.get("moneda") or "MXN"
        metodo_pago = d.get("metodo_pago") or "PUE - Pago en una sola exhibición"
        forma_pago = d.get("forma_pago") or "03 - Transferencia electrónica de fondos"

        tipo_uni = d.get("tipo_unidad") or ""
        eco_uni = d.get("eco_unidad") or ""
        placas_uni = d.get("placas") or ""
        marca_uni = d.get("marca_modelo") or ""
        cap_uni = d.get("capacidad") or ""
        aseg_uni = d.get("aseguradora") or ""
        poliza_uni = d.get("num_poliza") or ""

        chofer_nom = d.get("nombre_chofer") or ""
        chofer_rfc = d.get("rfc_chofer") or ""
        tipo_lic = d.get("tipo_licencia") or ""
        num_lic = d.get("num_licencia") or ""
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

        # ===== ENCABEZADO =====
        if ruta_logo and os.path.exists(ruta_logo):
            try:
                pdf.image(ruta_logo, 14, 11, 34)
            except Exception:
                pass

        pdf.set_xy(52, 11)
        pdf.set_font("helvetica", "B", 16)
        pdf.set_text_color(*verde_teal)
        pdf.cell(54, 8, safe_str("Comprobante / Carta Porte"), ln=1)

        pdf.set_x(52)
        pdf.set_font("helvetica", "B", 8)
        pdf.set_text_color(*texto_oscuro)
        pdf.cell(54, 5, safe_str(razon_social), ln=1)

        x_cur = 104
        y_enc = 12
        cols_enc = [
            ("Folio:", folio_val, 17),
            ("Serie:", "-", 10),
            ("Fecha de Expedición:", ahora_pdf, 34),
            ("Lugar de Expedición:", cp_expedicion, 20),
            ("Tipo:", "Traslado", 13),
        ]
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
        pdf.multi_cell(92, 4.6, safe_str(f"{razon_social}\n{rfc_emisor}\n{origen_dir}"))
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
        pdf.multi_cell(90, 4.6, safe_str(f"{receptor_nom}\n{receptor_rfc}\n{receptor_dir}"))
        pdf.ln(1)
        pdf.set_x(108)
        pdf.set_font("helvetica", "", 7.5)
        pdf.multi_cell(90, 4.6, safe_str(f"Régimen Fiscal: {regimen_receptor}\nUso CFDI: {uso_cfdi}"))
        y_fin_der = pdf.get_y()

        pdf.set_y(max(y_fin_izq, y_fin_der) + 4.5)
        linea_divisora(gris_linea, 0.3)
        pdf.ln(4.5)

        # ===== CONCEPTO =====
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
            prod_sat,
            unid_sat,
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
        pdf.cell(56, 5.5, safe_str(receptor_dir[:40]), ln=0)
        pdf.cell(42, 5.5, safe_str(receptor_rfc), ln=0)
        pdf.cell(64, 5.5, safe_str(receptor_nom), ln=1)
        pdf.ln(1.5)

        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(38, 5, safe_str("Fecha/Hora Salida/Llegada"), ln=0)
        pdf.cell(42, 5, safe_str("Distancia Recorrida"), ln=0)
        pdf.cell(106, 5, safe_str("Domicilio"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(38, 5.5, safe_str(fecha_lleg), ln=0)
        pdf.cell(42, 5.5, safe_str(dist_destino), ln=0)
        pdf.cell(106, 5.5, safe_str(receptor_dir), ln=1)

        # ===== MERCANCÍAS Y AUTOTRANSPORTE =====
        titulo_seccion("Mercancías")
        pdf.set_font("helvetica", "B", 7.5)
        pdf.cell(44, 5, safe_str("Descripción"), ln=0)
        pdf.cell(56, 5, safe_str("Cantidad"), ln=0)
        pdf.cell(24, 5, safe_str("Clave Unidad"), ln=0)
        pdf.cell(34, 5, safe_str("Material Peligroso"), ln=0)
        pdf.cell(28, 5, safe_str("Peso KG"), ln=1)

        pdf.set_font("helvetica", "", 7.5)
        pdf.cell(44, 5.5, safe_str(desc_merc[:28]), ln=0)
        pdf.cell(56, 5.5, safe_str(cant_merc[:34]), ln=0)
        pdf.cell(24, 5.5, safe_str(unid_sat), ln=0)
        pdf.cell(34, 5.5, safe_str("Sí (1075)"), ln=0)
        pdf.cell(28, 5.5, safe_str(peso_merc), ln=1)

        titulo_seccion("Autotransporte Federal y Figura")
        pdf.set_font("helvetica", "", 7.5)
        pdf.multi_cell(
            186,
            4.8,
            safe_str(
                f"Unidad: {tipo_uni} | Eco: {eco_uni} | Placas: {placas_uni} | Marca: {marca_uni} | Capacidad: {cap_uni}\n"
                f"Permiso SCT: {permiso_sct} | Aseguradora: {aseg_uni} | Póliza: {poliza_uni}\n"
                f"Operador: {chofer_nom} | RFC: {chofer_rfc} | Licencia: {tipo_lic} ({num_lic})"
            ),
        )

        # ===== OBSERVACIONES Y QR HACIA URL DEL PDF =====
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

        qr_path = generar_qr_tempfile(url_qr_pdf)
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
                f"Consulta PDF: {url_qr_pdf}"
            ),
        )

        out = pdf.output(dest="S")
        if isinstance(out, str):
            return out.encode("latin1")
        return bytes(out)
    finally:
        if qr_path and os.path.exists(qr_path):
            try:
                os.remove(qr_path)
            except Exception:
                pass
