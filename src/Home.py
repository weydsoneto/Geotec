import streamlit as st
import pandas as pd
from db import get_connection
from auth import login

st.set_page_config(
    page_title="Sistema Geotécnico",
    page_icon="🏗️",
    layout="wide"
)

# Render Login
if not login():
    st.stop()

# --- CONTENT BELOW IS ONLY SHOWN IF LOGGED IN ---

st.title("🏗️ Sistema de Controle de Sondagem e Medição")

st.markdown(f"""
### Bem-vindo, {st.session_state['username']}!
Role atual: **{st.session_state['user_role']}**

Este sistema auxilia no controle de atividades geotécnicas. Use o menu lateral para navegar.
""")

# Quick Stats
conn = get_connection()
try:
    df_os = pd.read_sql("SELECT count(*) as count FROM service_orders", conn)
    df_points = pd.read_sql("SELECT count(*) as count FROM points", conn)
    df_exec = pd.read_sql("SELECT count(*) as count FROM execution_data", conn)

    col1, col2, col3 = st.columns(3)
    col1.metric("Ordens de Serviço", df_os.iloc[0]['count'])
    col2.metric("Pontos Cadastrados", df_points.iloc[0]['count'])
    col3.metric("Pontos Executados", df_exec.iloc[0]['count'])
except Exception as e:
    st.error(f"Erro ao carregar estatísticas: {e}")
finally:
    conn.close()
