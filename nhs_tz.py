import streamlit as st
import psycopg2
import pandas as pd
import os
import random
import hashlib
import urllib.parse
from datetime import datetime, timezone, timedelta
from fpdf import FPDF

st.set_page_config(page_title="NHS TZ - National EHR & HMS", page_icon="🏥", layout="wide")

DATABASE_URL = os.environ.get("DATABASE_URL") or st.secrets["DATABASE_URL"]

def get_conn():
    return psycopg2.connect(DATABASE_URL, connect_timeout=10)

def soma_jedwali(cur, query, params=()):
    cur.execute(query, params)
    safu = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=safu)

def hash_pass(p):
    return hashlib.sha256(p.encode()).hexdigest()

def soma_kiasi(txt):
    try:
        safi = str(txt).replace(",", "").strip()
        return float(safi) if safi else 0.0
    except ValueError:
        return 0.0

def wakati_tz():
    sasa = datetime.now(timezone(timedelta(hours=3)))
    return sasa.strftime("%Y-%m-%d"), sasa.strftime("%Y%m%d"), sasa.strftime("%d/%m/%Y | Saa %H:%M:%S")

def link_whatsapp(simu, ujumbe):
    namba = "".join(filter(str.isdigit, str(simu)))
    if namba.startswith("0"): namba = "255" + namba[1:]
    elif len(namba) == 9: namba = "255" + namba
    return f"https://whatsapp.com{namba}&text={urllib.parse.quote(ujumbe)}" if len(namba) >= 11 else None

def pdf_risiti_hospitali(hosp, t, p):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, f"{hosp.upper()}", ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 8, f"OFFICIAL MEDICAL RECEIPT | Receipt: {t['receipt_no']} | Date: {t['visit_date']}", ln=True, align="C")
    pdf.ln(5)
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 8, f"Patient: {p['full_name']} | NIDA: {p['nida']} | Ticket: {t['ticket_no']}", ln=True)
    pdf.cell(0, 8, f"Payment Mode: {t['pay_method']}", ln=True)
    pdf.ln(3)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(110, 8, "Medical Service", 1)
    pdf.cell(80, 8, "Amount (TZS)", 1, ln=True)
    pdf.set_font("Arial", "", 11)
    pdf.cell(110, 8, "1. Consultation Fee", 1); pdf.cell(80, 8, f"{float(t['cons_fee']):,.0f}", 1, ln=True)
    pdf.cell(110, 8, "2. Laboratory Tests", 1); pdf.cell(80, 8, f"{float(t['lab_fee']):,.0f}", 1, ln=True)
    pdf.cell(110, 8, "3. Pharmacy / Medication", 1); pdf.cell(80, 8, f"{float(t['pharm_fee']):,.0f}", 1, ln=True)
    jumla = float(t['cons_fee']) + float(t['lab_fee']) + float(t['pharm_fee'])
    pdf.set_font("Arial", "B", 12)
    pdf.cell(110, 10, "TOTAL PAID (TZS)", 1); pdf.cell(80, 10, f"{jumla:,.0f}", 1, ln=True)
    return bytes(pdf.output(dest="S").encode("latin1"))

def onyesha_logo_nhs():
    st.markdown("""
    <style>
        @keyframes pulseNhs { 0%, 100% { opacity: 1; text-shadow: 0 0 10px currentColor; } 50% { opacity: 0.35; } }
        .nhs-let { display:inline-block; font-size:22px; font-weight:900; letter-spacing:2px; animation: pulseNhs 1.6s infinite; }
    </style>
    <div style="display:inline-flex; align-items:center; gap:10px; padding:8px 16px; border-radius:12px; background:#000; border:1.5px solid #38BDF8; margin-bottom:12px;">
        <span style="font-size:26px;">🏥</span>
        <div>
            <div>
                <span class="nhs-let" style="color:#38BDF8;">N</span>
                <span class="nhs-let" style="color:#4ADE80; animation-delay:0.2s;">H</span>
                <span class="nhs-let" style="color:#FACC15; animation-delay:0.4s;">S</span>
                <span style="display:inline-block; width:8px;"></span>
                <span class="nhs-let" style="color:#F472B6; animation-delay:0.6s;">T</span>
                <span class="nhs-let" style="color:#FB923C; animation-delay:0.8s;">Z</span>
            </div>
            <div style="font-size:10px; color:#cbd5e1; letter-spacing:1px;">TANZANIA NATIONAL EHR & HOSPITAL MANAGEMENT SYSTEM</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<style>
    .stApp { background-color: #000000 !important; color: #FFFFFF !important; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #0F172A 0%, #0369A1 100%) !important; border-right: 2px solid #38BDF8; }
    [data-testid="stMainBlockContainer"] { max-width: 900px !important; margin: 1rem auto !important; background-color: #050505 !important; border: 1.5px solid #1E293B !important; border-radius: 16px !important; padding: 1.8rem !important; }
    input, textarea { background-color: #000000 !important; color: #FFFFFF !important; border: 1.5px solid #475569 !important; }
    [data-testid="stAlert"] { background-color: #000000 !important; border: 1.5px solid #38BDF8 !important; color: #38BDF8 !important; }
</style>
""", unsafe_allow_html=True)

if "nhs_user" not in st.session_state:
    st.session_state.nhs_user = None

onyesha_logo_nhs()


conn = get_conn()
cur = conn.cursor()

# Angalia kama Super Admin ameshaundwa
cur.execute("SELECT COUNT(*) FROM nhs_staff WHERE role = 'SUPER_ADMIN'")
has_super = cur.fetchone()[0] > 0

if not has_super:
    st.warning("⚙️ FIRST-TIME SETUP: Create Platform Super Administrator (Hospital Code: SYSTEM)")
    sa_user = st.text_input("Super Admin Username", placeholder="e.g. superadmin")
    sa_name = st.text_input("Full Name", placeholder="Platform Super Admin")
    sa_email = st.text_input("Email")
    sa_phone = st.text_input("Phone (07...)")
    sa_p1 = st.text_input("Password (min 6)", type="password")
    sa_p2 = st.text_input("Confirm Password", type="password")
    if st.button("✅ Create Super Admin", type="primary"):
        if len(sa_p1) < 6 or sa_p1 != sa_p2 or not sa_user.strip():
            st.error("Check username and matching password (min 6 chars)!")
        else:
            cur.execute("INSERT INTO nhs_tenants (code, name, active, counter) VALUES ('SYSTEM', 'NHS TZ National Administration', TRUE, 1001) ON CONFLICT DO NOTHING")
            cur.execute("INSERT INTO nhs_staff (tenant_code, username, password_hash, full_name, license_no, role, email, phone) VALUES ('SYSTEM', %s, %s, %s, 'SUPER', 'SUPER_ADMIN', %s, %s)", (sa_user.strip(), hash_pass(sa_p1), sa_name.strip(), sa_email.strip(), sa_phone.strip()))
            conn.commit()
            st.success("Super Admin created! Log in using Hospital Code: SYSTEM")
            st.rerun()

elif st.session_state.nhs_user is None:
    st.subheader("🔐 NHS TZ Staff & Hospital Login")
    t_code = st.text_input("Hospital Code (e.g. SYSTEM, MNH, KCMC)", placeholder="Enter Hospital Code...").upper().strip()
    u_name = st.text_input("Username", placeholder="Enter username...").strip()
    u_pass = st.text_input("Password", type="password", placeholder="Enter password...")

    if st.button("Sign In to NHS TZ", type="primary"):
        cur.execute("""
            SELECT s.id, s.tenant_code, s.username, s.full_name, s.license_no, s.role, t.name, t.active
            FROM nhs_staff s JOIN nhs_tenants t ON s.tenant_code = t.code
            WHERE s.tenant_code = %s AND s.username = %s AND s.password_hash = %s
        """, (t_code, u_name, hash_pass(u_pass)))
        row = cur.fetchone()
        if not row:
            st.error("Invalid Hospital Code, Username, or Password!")
        elif not row[7]:
            st.error("This hospital account is SUSPENDED. Contact Super Admin.")
        else:
            st.session_state.nhs_user = {
                "id": row[0], "tenant": row[1], "user": row[2],
                "name": row[3], "license": row[4], "role": row[5], "hospital": row[6]
            }
            st.rerun()


else:
    me = st.session_state.nhs_user
    role = me["role"]
    tenant = me["tenant"]
    hosp_name = me["hospital"]
    tarehe_leo, tarehe_compact, muda_tz = wakati_tz()

    # Jina la Hospitali linatembea nyuma ya skrini
    mstari_hosp = (f"🏥 {hosp_name.upper()} [{tenant}]  •  ") * 10
    st.markdown(f"""
    <style>
        @keyframes moveHosp {{ 0% {{ transform: translateX(0%); }} 100% {{ transform: translateX(-50%); }} }}
        .hosp-bg {{ position:fixed; top:45%; left:0; white-space:nowrap; font-size:44px; font-weight:900; color:rgba(56,189,248,0.08); pointer-events:none; z-index:0; animation: moveHosp 25s linear infinite; }}
    </style>
    <div class="hosp-bg">{mstari_hosp}</div>
    """, unsafe_allow_html=True)

    st.sidebar.markdown(f"### 🏥 {hosp_name} [`{tenant}`]")
    st.sidebar.write(f"👤 **{me['name']}** ({role})")
    st.sidebar.caption(f"🕒 {muda_tz}")

    # Panga Menu kulingana na Role (kama kwenye C++)
    if role == "SUPER_ADMIN":
        menus = ["1. Manage & Register Hospitals (Tenants)", "2. Change My Password"]
    else:
        menus = []
        if role in ["ADMIN", "RECEPTION_CASHIER"]:
            menus += ["1. Reception: Patient Triage & Ticket", "2. Active Tickets List", "6. Cashier: Billing & Receipt", "7. Edit Patient Record"]
        if role in ["ADMIN", "DOCTOR"]:
            menus.append("3. Doctor: National EHR & Consultation")
        if role in ["ADMIN", "LAB"]:
            menus.append("4. Laboratory: Enter Test Results")
        if role in ["ADMIN", "PHARMACY"]:
            menus.append("5. Pharmacy: Dispense Medication")
        if role == "ADMIN":
            menus.append("8. Hospital Staff Management")
        menus.append("9. Change My Password")

    top_nav1, top_nav2 = st.columns([3.5, 1])
    with top_nav1:
        chaguo_menu = st.selectbox("📌 SELECT NHS TZ MODULE:", menus)
    with top_nav2:
        st.write("")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.nhs_user = None
            st.rerun()

    # --- SUPER ADMIN: REGISTER & MANAGE HOSPITALS ---
    if chaguo_menu.startswith("1. Manage"):
        st.header("👑 Registered Hospitals (Multi-Tenant Control)")
        df_t = soma_jedwali(cur, "SELECT code AS Code, name AS Hospital_Name, active AS Active, counter AS Ticket_Counter FROM nhs_tenants WHERE code <> 'SYSTEM' ORDER BY name")
        st.dataframe(df_t, use_container_width=True, hide_index=True)

        st.subheader("➕ Register New Hospital")
        h_name = st.text_input("Hospital Name", placeholder="e.g. Muhimbili National Hospital")
        h_code = st.text_input("Hospital Code (2-8 chars)", placeholder="e.g. MNH").upper().strip()
        a_name = st.text_input("Hospital Admin Full Name")
        a_user = st.text_input("Admin Username")
        a_pass = st.text_input("Admin Password (min 6)", type="password")
        a_email = st.text_input("Admin Email")
        a_phone = st.text_input("Admin Phone (07...)")
        if st.button("Register Hospital", type="primary"):
            if not h_name or len(h_code) < 2 or h_code == "SYSTEM" or len(a_pass) < 6:
                st.error("Check hospital name, unique code, and password (min 6)!")
            else:
                try:
                    cur.execute("INSERT INTO nhs_tenants (code, name, active, counter) VALUES (%s, %s, TRUE, 1001)", (h_code, h_name.strip()))
                    cur.execute("INSERT INTO nhs_staff (tenant_code, username, password_hash, full_name, license_no, role, email, phone) VALUES (%s,%s,%s,%s,'ADMIN','ADMIN',%s,%s)", (h_code, a_user.strip(), hash_pass(a_pass), a_name.strip(), a_email.strip(), a_phone.strip()))
                    conn.commit()
                    st.success(f"Hospital {h_name} [{h_code}] registered! Admin Username: {a_user}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")

    # --- 1. RECEPTION: PATIENT TRIAGE & TICKET ---
    elif chaguo_menu.startswith("1. Reception"):
        st.header("🎫 Patient Registration, Triage & Outpatient Ticket")
        nida = st.text_input("NIDA Number (National ID)", placeholder="e.g. 19950512-14102-00001-22").strip()
        p_name = st.text_input("Patient Full Name")
        p_phone = st.text_input("Phone Number (for SMS/WhatsApp)", placeholder="0712345678")
        c1, c2, c3 = st.columns(3)
        dob = c1.text_input("Date of Birth", placeholder="YYYY-MM-DD")
        blood = c2.selectbox("Blood Group", ["Unknown", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
        ins = c3.selectbox("Insurance Scheme", ["CASH", "NHIF", "STRATEGIS", "JUBILEE", "BRITAM"])

        v1, v2, v3, v4 = st.columns(4)
        temp = v1.text_input("Temp (°C)", placeholder="36.8") or "36.8"
        bp = v2.text_input("Blood Pressure", placeholder="120/80") or "120/80"
        wt = v3.text_input("Weight (kg)", placeholder="68") or "68"
        fee_txt = v4.text_input("Consultation Fee (TZS)", placeholder="15,000")

        if st.button("✅ Register Patient & Issue Ticket", type="primary"):
            if not nida or not p_name or not p_phone:
                st.error("NIDA, Full Name, and Phone are required!")
            else:
                cons_fee = soma_kiasi(fee_txt) if fee_txt.strip() else 15000.0
                cur.execute("""
                    INSERT INTO nhs_patients (nida, full_name, phone, dob, blood_group, insurance)
                    VALUES (%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (nida) DO UPDATE SET full_name=EXCLUDED.full_name, phone=EXCLUDED.phone, insurance=EXCLUDED.insurance
                """, (nida, p_name.strip(), p_phone.strip(), dob.strip(), blood, ins))

                cur.execute("SELECT counter FROM nhs_tenants WHERE code = %s", (tenant,))
                cnt = cur.fetchone()[0]
                q_no = cnt - 1000
                tkt_no = f"TKT-{tenant}-{tarehe_compact}-{cnt}"
                vitals_str = f"Temp: {temp}C | BP: {bp} | Weight: {wt}kg"

                cur.execute("UPDATE nhs_tenants SET counter = counter + 1 WHERE code = %s", (tenant,))
                cur.execute("""
                    INSERT INTO nhs_tickets (ticket_no, tenant_code, queue_no, visit_date, nida, vitals, cons_fee)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                """, (tkt_no, tenant, q_no, tarehe_leo, nida, vitals_str, cons_fee))
                conn.commit()

                st.success(f"Ticket Issued: **{tkt_no}** | Queue: **#{q_no}**")
                sms = f"Habari {p_name}, umesajiliwa {hosp_name}. Tiketi yako ni {tkt_no} (Foleni #{q_no})."
                wa = link_whatsapp(p_phone, sms)
                if wa: st.link_button("📲 Send Ticket via WhatsApp", wa)

    # --- 2. ACTIVE TICKETS LIST ---
    elif chaguo_menu.startswith("2. Active"):
        st.header(f"📋 Active Tickets — {hosp_name}")
        df_k = soma_jedwali(cur, """
            SELECT k.ticket_no AS Ticket, k.queue_no AS Queue, k.visit_date AS Date, k.nida AS NIDA,
                   p.full_name AS Patient, k.diagnosis AS Diagnosis, k.paid AS Paid, k.receipt_no AS Receipt
            FROM nhs_tickets k JOIN nhs_patients p ON k.nida = p.nida
            WHERE k.tenant_code = %s ORDER BY k.queue_no DESC
        """, (tenant,))
        st.dataframe(df_k, use_container_width=True, hide_index=True)

    # --- 3. DOCTOR: NATIONAL EHR & CONSULTATION ---
    elif chaguo_menu.startswith("3. Doctor"):
        st.header("🩺 Doctor Consultation & National EHR (Shared Across Tanzania)")
        q_search = st.text_input("Enter Ticket Number OR Patient NIDA", placeholder="e.g. TKT-... or NIDA").strip()
        if q_search:
            cur.execute("SELECT * FROM nhs_tickets WHERE ticket_no = %s AND tenant_code = %s", (q_search, tenant))
            t_row = cur.fetchone()
            nida_found = t_row[4] if t_row else q_search

            cur.execute("SELECT * FROM nhs_patients WHERE nida = %s", (nida_found,))
            p_row = cur.fetchone()
            if not p_row:
                st.error("Patient or Ticket not found!")
            else:
                st.info(f"**Patient:** {p_row[1]} | **NIDA:** {p_row[0]} | **Blood:** {p_row[4]} | **Insurance:** {p_row[5]}")
                st.subheader("🌍 National Medical History (All Hospitals)")
                df_h = soma_jedwali(cur, "SELECT visit_date AS Date, hospital_name AS Hospital, diagnosis AS Diagnosis, lab_info AS Lab, prescription AS Rx, doctor_info AS Doctor FROM nhs_history WHERE nida = %s ORDER BY id DESC", (nida_found,))
                if df_h.empty:
                    st.write("No previous national records.")
                else:
                    st.dataframe(df_h, use_container_width=True, hide_index=True)

                if t_row:
                    st.divider()
                    st.subheader(f"✍️ Active Visit Consultation ({t_row[0]}) — Vitals: {t_row[5]}")
                    diag = st.text_input("Diagnosis", placeholder="Enter clinical diagnosis...")
                    lab_ord = st.text_input("Lab Tests Ordered (leave blank if None)", placeholder="e.g. Malaria MRDT, FBP")
                    rx = st.text_area("Prescription (Medications)", placeholder="e.g. Artemether/Lumefantrine 20/120mg...")
                    if st.button("💾 Save Consultation to National EHR", type="primary"):
                        if not diag.strip():
                            st.error("Diagnosis is required!")
                        else:
                            l_val = lab_ord.strip() if lab_ord.strip() else "None"
                            r_val = rx.strip() if rx.strip() else "None"
                            cur.execute("UPDATE nhs_tickets SET diagnosis = %s, lab_ordered = %s, prescription = %s WHERE ticket_no = %s", (diag.strip(), l_val, r_val, t_row[0]))


    # --- 4. LABORATORY ---
    elif chaguo_menu.startswith("4. Laboratory"):
        st.header("🔬 Laboratory Test Results")
        t_no = st.text_input("Enter Ticket Number").strip()
        if t_no:
            cur.execute("SELECT k.*, p.full_name FROM nhs_tickets k JOIN nhs_patients p ON k.nida = p.nida WHERE k.ticket_no = %s AND k.tenant_code = %s", (t_no, tenant))
            tk = cur.fetchone()
            if not tk:
                st.error("Ticket not found in this hospital!")
            else:
                st.info(f"Patient: **{tk[16]}** | Ordered Tests: **{tk[7]}**")
                res = st.text_area("Laboratory Results")
                fee_txt = st.text_input("Laboratory Fee (TZS)", placeholder="10,000")
                if st.button("💾 Save Lab Results", type="primary"):
                    l_fee = soma_kiasi(fee_txt) if fee_txt.strip() else 10000.0
                    cur.execute("UPDATE nhs_tickets SET lab_result = %s, lab_fee = %s WHERE ticket_no = %s", (res.strip(), l_fee, t_no))
                    conn.commit()
                    st.success("Lab results and charges saved!")

    # --- 5. PHARMACY ---
    elif chaguo_menu.startswith("5. Pharmacy"):
        st.header("💊 Pharmacy Dispensing")
        t_no = st.text_input("Enter Ticket Number").strip()
        if t_no:
            cur.execute("SELECT k.*, p.full_name FROM nhs_tickets k JOIN nhs_patients p ON k.nida = p.nida WHERE k.ticket_no = %s AND k.tenant_code = %s", (t_no, tenant))
            tk = cur.fetchone()
            if not tk:
                st.error("Ticket not found in this hospital!")
            else:
                st.info(f"Patient: **{tk[16]}** | Prescription: **{tk[9]}**")
                fee_txt = st.text_input("Medication Cost (TZS)", placeholder="12,000")
                if st.button("✅ Dispense & Add to Bill", type="primary"):
                    p_fee = soma_kiasi(fee_txt) if fee_txt.strip() else 12000.0
                    cur.execute("UPDATE nhs_tickets SET pharm_fee = %s WHERE ticket_no = %s", (p_fee, t_no))
                    conn.commit()
                    st.success("Medication dispensed and charges added to Cashier bill!")

    # --- 6. CASHIER: BILLING & RECEIPT ---
    elif chaguo_menu.startswith("6. Cashier"):
        st.header("💵 Cashier Billing & Official Receipt")
        t_no = st.text_input("Enter Ticket Number").strip()
        if t_no:
            cur.execute("SELECT * FROM nhs_tickets WHERE ticket_no = %s AND tenant_code = %s", (t_no, tenant))
            tk = cur.fetchone()
            if not tk:
                st.error("Ticket not found!")
            else:
                cur.execute("SELECT * FROM nhs_patients WHERE nida = %s", (tk[4],))
                pt = cur.fetchone()
                total = float(tk[10]) + float(tk[11]) + float(tk[12])
                st.write(f"**Patient:** {pt[1]} | **NIDA:** {pt[0]} | **Status:** {'✅ PAID' if tk[13] else '⏳ UNPAID'}")
                st.write(f"Consultation: `{float(tk[10]):,.0f}` | Lab: `{float(tk[11]):,.0f}` | Pharmacy: `{float(tk[12]):,.0f}`")
                st.subheader(f"TOTAL DUE: Tsh {total:,.0f}/=")

                t_dict = {"ticket_no": tk[0], "visit_date": tk[3], "cons_fee": tk[10], "lab_fee": tk[11], "pharm_fee": tk[12], "pay_method": tk[14], "receipt_no": tk[15]}
                p_dict = {"nida": pt[0], "full_name": pt[1]}

                if tk[13]:
                    st.download_button("📄 Download Official Receipt (PDF)", data=pdf_risiti_hospitali(hosp_name, t_dict, p_dict), file_name=f"{tk[15]}.pdf", mime="application/pdf")
                else:
                    mode = st.selectbox("Payment Method", ["CASH", "M-PESA / MOBILE MONEY", "NHIF INSURANCE"])
                    if st.button("✅ Confirm Payment & Generate Receipt", type="primary"):
                        rcpt = f"RCPT-{random.randint(100000, 999999)}"
                        cur.execute("UPDATE nhs_tickets SET paid = TRUE, pay_method = %s, receipt_no = %s WHERE ticket_no = %s", (mode, rcpt, t_no))
                        conn.commit()
                        t_dict["pay_method"], t_dict["receipt_no"] = mode, rcpt
                        st.success(f"Payment Confirmed! Receipt: {rcpt}")
                        st.download_button("📄 Download Official Receipt (PDF)", data=pdf_risiti_hospitali(hosp_name, t_dict, p_dict), file_name=f"{rcpt}.pdf", mime="application/pdf")

    # --- 7. EDIT PATIENT ---
    elif chaguo_menu.startswith("7. Edit"):
        st.header("✏️ Edit Patient Demographics")
        nida_e = st.text_input("Patient NIDA").strip()
        if nida_e:
            cur.execute("SELECT * FROM nhs_patients WHERE nida = %s", (nida_e,))
            pt = cur.fetchone()
            if not pt: st.error("Patient not found!")
            else:
                nn = st.text_input("Full Name", value=pt[1])
                np = st.text_input("Phone", value=pt[2])
                nd = st.text_input("DOB", value=pt[3] or "")
                if st.button("Update Patient"):
                    cur.execute("UPDATE nhs_patients SET full_name=%s, phone=%s, dob=%s WHERE nida=%s", (nn, np, nd, nida_e))
                    conn.commit()
                    st.success("Patient updated!")

    # --- 8. HOSPITAL STAFF MANAGEMENT ---
    elif chaguo_menu.startswith("8. Hospital"):
        st.header(f"👥 Staff Management — {hosp_name}")
        df_s = soma_jedwali(cur, "SELECT username AS Username, full_name AS Name, license_no AS License, role AS Role, phone AS Phone FROM nhs_staff WHERE tenant_code = %s", (tenant,))
        st.dataframe(df_s, use_container_width=True, hide_index=True)
        st.subheader("➕ Add Hospital Staff")
        s_name = st.text_input("Staff Full Name")
        s_lic = st.text_input("License / Staff ID")
        s_role = st.selectbox("Role", ["DOCTOR", "RECEPTION_CASHIER", "LAB", "PHARMACY", "ADMIN"])
        s_user = st.text_input("Username")
        s_pass = st.text_input("Password (min 6)", type="password")
        s_phone = st.text_input("Phone")
        if st.button("Create Staff Account", type="primary"):
            if len(s_pass) >= 6 and s_user.strip() and s_name.strip():
                try:
                    cur.execute("INSERT INTO nhs_staff (tenant_code, username, password_hash, full_name, license_no, role, phone) VALUES (%s,%s,%s,%s,%s,%s,%s)", (tenant, s_user.strip(), hash_pass(s_pass), s_name.strip(), s_lic.strip(), s_role, s_phone.strip()))
                    conn.commit()
                    st.success("Staff account created!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")

    # --- 9. CHANGE PASSWORD ---
    elif chaguo_menu.startswith("9. Change"):
        st.header("🔑 Change My Password")
        old_p = st.text_input("Current Password", type="password")
        new_p = st.text_input("New Password (min 6)", type="password")
        if st.button("Update Password", type="primary"):
            cur.execute("SELECT password_hash FROM nhs_staff WHERE id = %s", (me["id"],))
            if cur.fetchone()[0] != hash_pass(old_p):
                st.error("Wrong current password!")
            elif len(new_p) < 6:
                st.error("New password too short!")
            else:
                cur.execute("UPDATE nhs_staff SET password_hash = %s WHERE id = %s", (hash_pass(new_p), me["id"]))
                conn.commit()
                st.success("Password updated!")

    conn.close()
