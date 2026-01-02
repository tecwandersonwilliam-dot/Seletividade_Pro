import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
from fpdf import FPDF
import base64

# Configuração da Página
st.set_page_config(page_title="WM Seletividade Pro Web", layout="wide")

st.title("⚡ WM Seletividade & Demanda Pro")
st.subheader("Sistema de Engenharia para Laudos e Balanço de Fases")

# --- BARRA LATERAL (RESPONSÁVEL E QDC) ---
with st.sidebar:
    st.header("Dados do Laudo")
    tecnico = st.text_input("Responsável Técnico", "Wanderson William")
    art = st.text_input("Conselho / ART", "CREA/TRT-000000")
    qdc_nome = st.text_input("Identificação do QDC", "QDC-01")
    tensao = st.selectbox("Tensão (V)", [127, 220, 380, 440], index=1)
    
    st.divider()
    st.header("Proteção Geral")
    in_geral = st.number_input("In Geral (A)", value=63)
    curva_geral = st.selectbox("Curva Geral", ["B", "C", "D"], index=2)

# --- ENTRADA DE CIRCUITOS ---
st.write("### ➕ Adicionar Circuito")
col1, col2, col3, col4, col5 = st.columns(5)
with col1: c_nome = st.text_input("Nome", "C-01")
with col2: c_in = st.number_input("In (A)", value=16)
with col3: c_curva = st.selectbox("Curva", ["B", "C", "D"])
with col4: c_bitola = st.selectbox("Cabo (mm²)", [1.5, 2.5, 4.0, 6.0, 10.0], index=1)
with col5: c_fase = st.selectbox("Fase", ["R", "S", "T", "RS", "RT", "ST", "RST"])

if "circuitos" not in st.session_state:
    st.session_state.circuitos = []

if st.button("Adicionar Circuito na Lista"):
    pot = (tensao * c_in) / 1000
    st.session_state.circuitos.append({
        'nome': c_nome, 'in': c_in, 'curva': c_curva, 
        'bitola': c_bitola, 'fase': c_fase, 'pot': pot
    })

# --- TABELA E PROCESSAMENTO ---
if st.session_state.circuitos:
    st.write("### 📋 Relação de Circuitos")
    st.table(st.session_state.circuitos)
    
    if st.button("Limpar Lista"):
        st.session_state.circuitos = []
        st.rerun()

    # --- CÁLCULOS DE BALANÇO ---
    cargas = {"R": 0.0, "S": 0.0, "T": 0.0}
    for c in st.session_state.circuitos:
        for p in c['fase']:
            cargas[p] += c['pot'] / len(c['fase'])
    
    st.write("### ⚖️ Balanço de Fases (kVA)")
    b1, b2, b3 = st.columns(3)
    b1.metric("Fase R", f"{cargas['R']:.2f} kVA", f"{(cargas['R']*1000/tensao):.1f} A")
    b2.metric("Fase S", f"{cargas['S']:.2f} kVA", f"{(cargas['S']*1000/tensao):.1f} A")
    b3.metric("Fase T", f"{cargas['T']:.2f} kVA", f"{(cargas['T']*1000/tensao):.1f} A")

    # --- GRÁFICO ---
    st.write("### 📉 Estudo de Seletividade")
    fig, ax = plt.subplots(figsize=(8, 4))
    cp = np.logspace(0, 3.5, 500)
    ax.loglog(cp, np.clip(100/((cp/in_geral)**2.5), 0.02, 1000), 'b-', lw=3, label=f"Geral {in_geral}A")
    for c in st.session_state.circuitos:
        ax.loglog(cp, np.clip(80/((cp/c['in'])**2.5), 0.02, 1000), '--', label=c['nome'])
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    st.pyplot(fig)

    # --- FUNÇÃO GERAR PDF ---
    def gerar_pdf():
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 14)
        pdf.cell(190, 10, "LAUDO TÉCNICO - VERSÃO MOBILE", ln=True, align="C")
        pdf.set_font("Arial", "", 10)
        pdf.cell(95, 8, f"Responsável: {tecnico}", 1); pdf.cell(95, 8, f"QDC: {qdc_nome}", 1, 1)
        pdf.ln(5)
        pdf.multi_cell(0, 5, f"Balanço de Fases:\nR: {cargas['R']:.2f}kVA | S: {cargas['S']:.2f}kVA | T: {cargas['T']:.2f}kVA")
        return pdf.output(dest='S').encode('latin-1')

    pdf_data = gerar_pdf()
    st.download_button("📥 Baixar Laudo em PDF", data=pdf_data, file_name=f"Laudo_{qdc_nome}.pdf", mime="application/pdf")