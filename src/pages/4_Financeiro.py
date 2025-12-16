import streamlit as st
import pandas as pd
from db import get_connection
from auth import require_auth

st.set_page_config(page_title="Financeiro", page_icon="💰", layout="wide")

# SECURITY CHECK
require_auth(['admin'])

st.title("💰 Dashboard Financeiro")

conn = get_connection()

# Load Data
df_os = pd.read_sql("SELECT * FROM service_orders", conn)
df_pricing = pd.read_sql("SELECT * FROM pricing", conn)
df_points = pd.read_sql("SELECT * FROM points", conn)
df_exec = pd.read_sql("SELECT * FROM execution_data", conn)

conn.close()

if df_os.empty:
    st.warning("Sem dados para exibir.")
else:
    # Select OS
    selected_os_id = st.selectbox(
        "Selecione a Ordem de Serviço", 
        df_os['id'].tolist(),
        format_func=lambda x: df_os[df_os['id'] == x]['code'].values[0]
    )
    
    # Filter Data for Selected OS
    points_os = df_points[df_points['service_order_id'] == selected_os_id].copy()
    
    if points_os.empty:
        st.info("Nenhum ponto nesta O.S.")
    else:
        # Merge with Pricing
        full_data = points_os.merge(df_pricing, left_on='pricing_id', right_on='id', suffixes=('', '_price'))
        
        # Merge with Execution
        full_data = full_data.merge(df_exec, left_on='id', right_on='point_id', how='left', suffixes=('', '_exec'))
        
        # Calculate Predicted Value
        # Formula: Install + (SoilMeter * SoilPrice) + (RockMeter * RockPrice) + (CollectionCount * CollectionPrice)
        full_data['valor_previsto'] = (
            full_data['install_price'] + 
            (full_data['meter_price'] * full_data['expected_depth']) + 
            (full_data['rock_price'] * full_data['expected_rock_depth'].fillna(0)) +
            (full_data['collection_price'] * full_data['expected_collection_count'].fillna(0))
        )
        
        # Calculate Realized Value
        def calc_realized(row):
            if pd.notnull(row['execution_date']):
                soil = row['drilled_depth'] if pd.notnull(row['drilled_depth']) else 0
                rock = row['rock_depth'] if pd.notnull(row['rock_depth']) else 0
                coll = row['collection_count'] if pd.notnull(row['collection_count']) else 0
                
                return (
                    row['install_price'] + 
                    (row['meter_price'] * soil) + 
                    (row['rock_price'] * rock) + 
                    (row['collection_price'] * coll)
                )
            return 0.0

        full_data['valor_realizado'] = full_data.apply(calc_realized, axis=1)
        
        # Calculate Remaining
        full_data['valor_saldo'] = full_data['valor_previsto'] - full_data['valor_realizado']
        
        # --- KPIS ---
        total_previsto = full_data['valor_previsto'].sum()
        total_realizado = full_data['valor_realizado'].sum()
        percent_concluido = (total_realizado / total_previsto * 100) if total_previsto > 0 else 0
        
        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric("Faturamento Previsto Total", f"R$ {total_previsto:,.2f}")
        kpi2.metric("Faturamento Realizado", f"R$ {total_realizado:,.2f}")
        kpi3.metric("Progresso Financeiro", f"{percent_concluido:.1f}%")
        
        st.divider()
        
        st.subheader("Detalhamento por Ponto")
        display_cols = ['name', 'status', 'expected_depth', 'drilled_depth', 'valor_previsto', 'valor_realizado']
        st.dataframe(
            full_data[display_cols].style.format({
                'expected_depth': '{:.2f} m',
                'drilled_depth': '{:.2f} m', 
                'valor_previsto': 'R$ {:,.2f}',
                'valor_realizado': 'R$ {:,.2f}'
            }),
            use_container_width=True
        )
        
        # Chart
        st.subheader("Evolução")
        chart_data = full_data[['name', 'valor_previsto', 'valor_realizado']].set_index('name')
        st.bar_chart(chart_data)
