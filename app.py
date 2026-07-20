import streamlit as st
import pandas as pd
import plotly.express as px
from fpdf import FPDF
import io
import datetime

# --- 1. CORE LOGIC: NO-MISTAKE STOICHIOMETRY ---
def calculate_charge(target_moles, mw, assay, moisture, density=1.0, is_liquid=False):
    # Adjusts for Assay and Water content automatically
    assay_dec = assay / 100.0
    moisture_dec = moisture / 100.0
    # No-Mistake Formula
    required_mass = (target_moles * mw) / (assay_dec * (1 - moisture_dec))
    if is_liquid:
        return required_mass / density  # returns mL
    return required_mass  # returns grams

# --- 2. UI CONFIGURATION ---
st.set_page_config(page_title="SynthSmart Pro", layout="wide", page_icon="🧪")

# --- 3. SIDEBAR: GLOBAL SETTINGS (Traveling Features) ---
st.sidebar.title("🌍 Global Controls")
fx_rate = st.sidebar.number_input("Exchange Rate (1 USD to INR)", value=83.0)
currency = st.sidebar.radio("View Currency", ["INR (₹)", "USD ($)"])
project_id = st.sidebar.text_input("Project ID", "PROJ-001")
project_name = st.sidebar.text_input("Project Name", "2-chloro-4-nitro toluene")

# --- 4. PHASE 0: MANDATORY AUDIT & ROS FINALIZATION ---
st.header(f"Phase 0: {project_name} Audit")
with st.expander("📝 SELECT Audit & Patent Check (Mandatory)", expanded=True):
    col1, col2 = st.columns(2)
    with col1:
        safety = st.selectbox("Safety Risk", ["Low", "Medium", "High"])
        legal = st.selectbox("Patent Status (Google/WIPO)", ["Clear", "Pending", "Restricted"])
        if st.button("Fetch Patent Insights"):
            st.info("Simulated API: Found 3 relevant patents. Route ROS-2 shows 99.5% purity baseline.")
    with col2:
        eco = st.select_slider("Eco-Friendly Score", options=["Poor", "Fair", "Excellent"])
        cost_target = st.number_input("Target Price (USD/kg)", value=40.0)
    
    audit_notes = st.text_area("Audit Findings (Problems/Risks identified initially)")

# --- 5. PHASE 1: UNIVERSAL LOT & MATERIAL MANAGER ---
st.header("Phase 1: Material Manager (Lot-Specific)")
if 'materials' not in st.session_state:
    st.session_state.materials = []

with st.form("material_form"):
    st.write("Add Reagents/KSM (Dynamic Slots)")
    c1, c2, c3, c4 = st.columns(4)
    name = c1.text_input("Reagent Name")
    mw = c2.number_input("MW (g/mol)", value=100.0)
    assay = c3.number_input("Lot Assay (%)", value=99.0)
    moist = c4.number_input("Lot Moisture (%)", value=0.1)
    
    c5, c6, c7, c8 = st.columns(4)
    eq = c5.number_input("Molar Eq.", value=1.0)
    price = c6.number_input("Price (INR/Unit)", value=500.0)
    is_liq = c7.checkbox("Is Liquid?")
    dens = c8.number_input("Density (if Liq)", value=1.0)
    
    if st.form_submit_button("Add to Project Inventory"):
        st.session_state.materials.append({
            "Name": name, "MW": mw, "Assay": assay, "Moisture": moist,
            "Eq": eq, "Price": price, "is_liq": is_liq, "Density": dens
        })

if st.session_state.materials:
    st.table(pd.DataFrame(st.session_state.materials))
    if st.button("Clear Inventory"):
        st.session_state.materials = []
        st.rerun()

# --- 6. PHASE 2: REACTION EXECUTION SHEET (RES) ---
st.header("Phase 2: Execution & Calculated Values")
if st.session_state.materials:
    scale_moles = st.number_input("Scale (Moles of KSM)", value=1.0, min_value=0.001)
    
    res_list = []
    total_inr = 0
    
    for m in st.session_state.materials:
        target_m = m['Eq'] * scale_moles
        qty = calculate_charge(target_m, m['MW'], m['Assay'], m['Moisture'], m['Density'], m['is_liq'])
        cost = (qty/1000) * m['Price']
        total_inr += cost
        
        res_list.append({
            "Reagent": m['Name'],
            "Charge Qty": round(qty, 3),
            "Unit": "mL" if m['is_liq'] else "g",
            "Cost (INR)": round(cost, 2),
            "Cost (USD)": round(cost/fx_rate, 2)
        })
    
    res_df = pd.DataFrame(res_list)
    st.dataframe(res_df)
    
    t_usd = total_inr / fx_rate
    st.metric("Total Batch Cost (Estimated)", f"₹{total_inr:,.2f}", f"${t_usd:,.2f} USD")

    # PDF Generation Logic
    def generate_pdf(df, p_name, p_id):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(200, 10, txt="REACTION EXECUTION SHEET (RES)", ln=True, align='C')
        pdf.set_font("Arial", size=10)
        pdf.cell(200, 10, txt=f"Project: {p_name} ({p_id})", ln=True, align='L')
        pdf.cell(200, 10, txt=f"Date: {datetime.date.today()}", ln=True, align='L')
        pdf.ln(10)
        
        # Table Header
        pdf.set_font("Arial", 'B', 10)
        pdf.cell(60, 10, "Reagent", 1)
        pdf.cell(40, 10, "Qty", 1)
        pdf.cell(30, 10, "Unit", 1)
        pdf.cell(50, 10, "Cost (USD)", 1)
        pdf.ln()
        
        # Table Body
        pdf.set_font("Arial", size=10)
        for index, row in df.iterrows():
            pdf.cell(60, 10, str(row['Reagent']), 1)
            pdf.cell(40, 10, str(row['Charge Qty']), 1)
            pdf.cell(30, 10, str(row['Unit']), 1)
            pdf.cell(50, 10, f"${row['Cost (USD)']}", 1)
            pdf.ln()
        
        return pdf.output(dest='S').encode('latin-1')

    pdf_data = generate_pdf(res_df, project_name, project_id)
    st.download_button(label="📥 Download printable RES (PDF)", data=pdf_data, file_name=f"{project_id}_RES.pdf", mime="application/pdf")

# --- 7. PHASE 3: DOE & OPTIMIZATION ---
st.header("Phase 3: DOE Optimization (99.99% Purity)")
doe_input = st.data_editor(pd.DataFrame({
    "Run": [1, 2, 3, 4, 5], 
    "Temp (°C)": [10, 15, 20, 15, 15], 
    "Purity (%)": [99.5, 99.8, 99.99, 99.8, 99.8], 
    "ROI (%)": [0.08, 0.04, 0.02, 0.04, 0.04]
}))

fig = px.scatter_3d(doe_input, x='Temp (°C)', y='Purity (%)', z='ROI (%)', color='Purity (%)', title="Process Sweet Spot Visualization")
st.plotly_chart(fig)

st.success("Universal Framework Active. Ready for any molecule.")