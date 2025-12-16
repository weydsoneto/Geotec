import streamlit as st
import pandas as pd
from db import get_connection

import streamlit as st
import pandas as pd
from db import get_connection
from auth import require_auth

st.set_page_config(page_title="Diário de Campo", page_icon="🚜")

# SECURITY CHECK (Allows Admin and Execution Operator)
require_auth(['admin', 'operator_execution'])

st.title("🚜 Registro de Execução (Campo)")

# Filter Points
conn = get_connection()
df_os = pd.read_sql("SELECT id, code FROM service_orders", conn)
os_id = st.selectbox("Filtrar por Ordem de Serviço", df_os['id'].tolist(), format_func=lambda x: df_os[df_os['id']==x]['code'].values[0]) if not df_os.empty else None

if os_id:
    # Get pending points for this OS
    query = """
        SELECT id, name, expected_depth 
        FROM points 
        WHERE service_order_id = ? AND status != 'Done'
    """
    df_points = pd.read_sql(query, conn, params=(os_id,))
    
    if df_points.empty:
        st.success("Todos os pontos desta O.S. já foram executados!")
    else:
        point_option = st.selectbox(
            "Selecione o Ponto para Execução",
            df_points['id'].tolist(),
            format_func=lambda x: f"{df_points[df_points['id']==x]['name'].values[0]} (Prev: {df_points[df_points['id']==x]['expected_depth'].values[0]}m)"
        )
        
        st.divider()
        st.subheader("Dados de Execução")
        
        with st.form("exec_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            exec_date = col1.date_input("Data de Execução", format="DD/MM/YYYY")
            
            col_solo, col_rocha, col_col = st.columns(3)
            soil_depth = col_solo.number_input("Metragem Solo (m)", min_value=0.0, format="%.2f")
            rock_depth = col_rocha.number_input("Metragem Rocha (m)", min_value=0.0, format="%.2f")
            collection_count = col_col.number_input("Qtd. Coletas", min_value=0, step=1)
            
            submitted = st.form_submit_button("Salvar Execução")
            
            if submitted:
                try:
                    c = conn.cursor()
                    # Insert Execution Data
                    c.execute("""
                        INSERT INTO execution_data 
                        (point_id, execution_date, drilled_depth, rock_depth, collection_count)
                        VALUES (?, ?, ?, ?, ?)
                    """, (point_option, exec_date, soil_depth, rock_depth, collection_count))
                    
                    # Update Point Status
                    c.execute("UPDATE points SET status = 'Done' WHERE id = ?", (point_option,))
                    
                    conn.commit()
                    st.success("Execução registrada com sucesso!")
                    st.rerun() 
                    
                except Exception as e:
                    st.error(f"Erro ao salvar: {e}")

conn.close()
