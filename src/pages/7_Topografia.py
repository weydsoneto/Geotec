import streamlit as st
import pandas as pd
from db import get_connection
from auth import require_auth

st.set_page_config(page_title="Topografia", page_icon="🗺️")

# SECURITY CHECK (Admin and Topography Operator)
require_auth(['admin', 'operator_topography'])

st.title("🗺️ Registro de Topografia")

conn = get_connection()
df_os = pd.read_sql("SELECT id, code FROM service_orders", conn)
os_id = st.selectbox("Filtrar por Ordem de Serviço", df_os['id'].tolist(), format_func=lambda x: df_os[df_os['id']==x]['code'].values[0]) if not df_os.empty else None

if os_id:
    tab1, tab2 = st.tabs(["📝 Cadastro Manual", "📂 Importar CSV"])
    
    # --- MANUAL ENTRY ---
    with tab1:
        # Select points that DO NOT have topography data yet
        query = """
            SELECT p.id, p.name 
            FROM points p
            LEFT JOIN topography_data t ON p.id = t.point_id
            WHERE p.service_order_id = ? AND t.id IS NULL
        """
        df_points = pd.read_sql(query, conn, params=(os_id,))
        
        if df_points.empty:
            st.info("Todos os pontos desta O.S. já possuem topografia registrada (ou não há pontos).")
        else:
            point_option = st.selectbox(
                "Selecione o Ponto",
                df_points['id'].tolist(),
                format_func=lambda x: df_points[df_points['id']==x]['name'].values[0]
            )
            
            st.divider()
            
            with st.form("topo_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                # Renamed to Este/Norte as requested (Mapping: Este->Long, Norte->Lat)
                este = col1.number_input("Este (X) / Longitude", format="%.6f", value=0.0)
                norte = col2.number_input("Norte (Y) / Latitude", format="%.6f", value=0.0)
                
                veg_type = st.text_input("Tipo de Vegetação")
                
                has_trail = st.checkbox("Houve abertura de picada?")
                trail_meters = st.number_input("Metragem de Picada (m)", min_value=0.0)
                
                submitted = st.form_submit_button("Salvar Topografia")
                
                if submitted:
                    if trail_meters > 0 and not has_trail:
                        has_trail = True
                    
                    try:
                        c = conn.cursor()
                        # Mapping Este -> Longitude, Norte -> Latitude
                        c.execute("""
                            INSERT INTO topography_data
                            (point_id, latitude, longitude, vegetation_type, has_trail, trail_meters)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (point_option, norte, este, veg_type, has_trail, trail_meters))
                        conn.commit()
                        st.success("Dados de topografia salvos!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao salvar: {e}")

    # --- CSV IMPORT ---
    with tab2:
        st.subheader("Importar Topografia em Lote")
        st.markdown("""
        **Layout do CSV (separado por ponto e vírgula):**
        `Ponto;Este;Norte;Vegetacao;Metragem_Picada`
        
        *Exemplo:*
        `SP-01;200000.00;7000000.00;Cerrado;50.0`
        """)
        
        uploaded_file = st.file_uploader("Carregar CSV", type=["csv"])
        
        if uploaded_file:
            try:
                df_import = pd.read_csv(uploaded_file, sep=';', decimal=',')
                
                # Verify columns
                required_cols = ['Ponto', 'Este', 'Norte']
                if not all(col in df_import.columns for col in required_cols):
                    st.error(f"O CSV deve conter as colunas: {', '.join(required_cols)}")
                else:
                    if st.button("Processar Importação"):
                        c = conn.cursor()
                        success_count = 0
                        errors = []
                        
                        # Fetch all points for this OS to match by name
                        all_points = pd.read_sql("SELECT id, name FROM points WHERE service_order_id = ?", conn, params=(os_id,))
                        # Create a lookup dict: Name -> ID
                        lookup_points = dict(zip(all_points['name'], all_points['id']))
                        
                        for index, row in df_import.iterrows():
                            pt_name = str(row['Ponto']).strip()
                            pt_id = lookup_points.get(pt_name)
                            
                            if not pt_id:
                                errors.append(f"Linha {index+1}: Ponto '{pt_name}' não encontrado nesta O.S.")
                                continue
                                
                            # Check if already exists
                            c.execute("SELECT id FROM topography_data WHERE point_id = ?", (pt_id,))
                            if c.fetchone():
                                errors.append(f"Linha {index+1}: Ponto '{pt_name}' já tem topografia.")
                                continue
                            
                            # Values
                            val_este = row['Este']
                            val_norte = row['Norte']
                            val_veg = row.get('Vegetacao', '')
                            val_picada = row.get('Metragem_Picada', 0.0)
                            if pd.isna(val_veg): val_veg = ''
                            if pd.isna(val_picada): val_picada = 0.0
                            
                            has_trail_flag = val_picada > 0
                            
                            try:
                                c.execute("""
                                    INSERT INTO topography_data
                                    (point_id, latitude, longitude, vegetation_type, has_trail, trail_meters)
                                    VALUES (?, ?, ?, ?, ?, ?)
                                """, (pt_id, val_norte, val_este, val_veg, has_trail_flag, val_picada))
                                success_count += 1
                            except Exception as e:
                                errors.append(f"Linha {index+1}: Erro BD - {e}")
                        
                        conn.commit()
                        
                        if success_count > 0:
                            st.success(f"{success_count} registros importados com sucesso!")
                        
                        if errors:
                            st.error("Erros encontrados:")
                            for err in errors:
                                st.write(f"- {err}")
                        else:
                            if success_count > 0:
                                st.rerun()

            except Exception as e:
                st.error(f"Erro ao ler CSV: {e}")

conn.close()
