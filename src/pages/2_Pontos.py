import streamlit as st
import pandas as pd
from db import get_connection
import io
from auth import require_auth

st.set_page_config(page_title="Cadastro de Pontos", page_icon="📍")

# SECURITY CHECK
require_auth(['admin'])

st.title("📍 Cadastro de Pontos de Sondagem")

tab1, tab2, tab3 = st.tabs(["📝 Cadastro Manual", "📂 Importar CSV", "✏️ Editar / Excluir"])

def get_os_options():
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT id, code, client FROM service_orders", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def get_pricing_options():
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT id, name FROM pricing", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

df_os = get_os_options()
df_pricing = get_pricing_options()

# --- TAB 1: MANUAL ---
with tab1:
    st.header("Novo Ponto")
    
    missing_items = []
    if df_os.empty:
        missing_items.append("Ordens de Serviço")
    if df_pricing.empty:
        missing_items.append("Tabela de Preços")
        
    if missing_items:
        st.warning(f"⚠️ Cadastre primeiro: {', '.join(missing_items)} na página de Configuração.")
    
    if not missing_items:
        with st.form("form_point", clear_on_submit=True):
            name = st.text_input("Nome do Ponto", placeholder="Ex: SP-01")
            
            os_option = st.selectbox(
                "Ordem de Serviço", 
                df_os['id'].tolist(), 
                format_func=lambda x: df_os[df_os['id'] == x]['code'].values[0]
            )
            
            pricing_option = st.selectbox(
                "Tipo de Sondagem (Tabela de Preço)", 
                df_pricing['id'].tolist(),
                format_func=lambda x: df_pricing[df_pricing['id'] == x]['name'].values[0]
            )
            
            c1, c2, c3 = st.columns(3)
            expected_depth = c1.number_input("Metragem Solo Prevista (m)", min_value=0.0, format="%.2f")
            expected_rock = c2.number_input("Metragem Rocha Prevista (m)", min_value=0.0, format="%.2f")
            expected_coll = c3.number_input("Qtd. Coletas Prevista", min_value=0, step=1)
            
            c4, c5 = st.columns(2)
            start_date = c4.date_input("Início Previsto", value=None, format="DD/MM/YYYY")
            end_date = c5.date_input("Fim Previsto", value=None, format="DD/MM/YYYY")
            
            submitted = st.form_submit_button("Cadastrar Ponto")
            
            if submitted:
                if name:
                    try:
                        conn = get_connection()
                        c = conn.cursor()
                        
                        # Check for duplicates
                        c.execute("SELECT id FROM points WHERE name = ? AND service_order_id = ?", (name, os_option))
                        if c.fetchone():
                            st.warning(f"O Ponto '{name}' já existe nesta O.S.!")
                        else:
                            c.execute("""
                                INSERT INTO points (name, service_order_id, pricing_id, expected_depth, expected_rock_depth, expected_collection_count, expected_start_date, expected_end_date)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """, (name, os_option, pricing_option, expected_depth, expected_rock, expected_coll, start_date, end_date))
                            conn.commit()
                            st.success(f"Ponto {name} cadastrado!")
                            st.rerun()
                        conn.close()
                    except Exception as e:
                        st.error(f"Erro: {e}")
                else:
                    st.error("Nome é obrigatório.")

# --- TAB 2: IMPORT CSV ---
with tab2:
    st.header("Importação em Lote")
    st.markdown("""
    **Instruções do Arquivo CSV:**
    *   O arquivo deve conter cabeçalhos.
    *   Colunas obrigatórias: `Nome`, `Codigo_OS`, `Nome_Preco`
    *   Colunas de Medição (pelo menos uma): `Metragem_Solo`, `Metragem_Rocha`, `Qtd_Coletas`
    *   Colunas opcionais: `Data_Inicio`, `Data_Fim` (Formato AAAA-MM-DD)
    *   Separação por **vírgula** ou **ponto-e-vírgula**.
    """)
    
    uploaded_file = st.file_uploader("Carregar arquivo CSV", type=['csv'])
    
    if uploaded_file:
        try:
            uploaded_file.seek(0)
            df_upload = pd.read_csv(uploaded_file)
            
            if len(df_upload.columns) == 1:
                uploaded_file.seek(0)
                df_upload = pd.read_csv(uploaded_file, sep=';')
            
            df_upload.columns = df_upload.columns.str.strip()
            
            st.write("Pré-visualização:")
            st.dataframe(df_upload.head())
            
            # Allow flexible column names for Solo
            if 'Profundidade' in df_upload.columns and 'Metragem_Solo' not in df_upload.columns:
                df_upload.rename(columns={'Profundidade': 'Metragem_Solo'}, inplace=True)
            
            required_cols = {'Nome', 'Codigo_OS', 'Nome_Preco'}
            missing = required_cols - set(df_upload.columns)
            
            if missing:
                st.error(f"❌ Colunas faltando: {', '.join(missing)}")
            else:
                if st.button("Processar Importação"):
                    conn = get_connection()
                    c = conn.cursor()
                    
                    success_count = 0
                    errors = []
                    
                    lookup_os = dict(zip(df_os['code'], df_os['id']))
                    lookup_pricing = dict(zip(df_pricing['name'], df_pricing['id']))
                    
                    for index, row in df_upload.iterrows():
                        try:
                            os_val = str(row['Codigo_OS']).strip()
                            price_val = str(row['Nome_Preco']).strip()
                            point_name = str(row['Nome']).strip()
                            
                            # Metrics
                            val_solo = row.get('Metragem_Solo', 0.0)
                            val_rocha = row.get('Metragem_Rocha', 0.0)
                            val_coleta = row.get('Qtd_Coletas', 0)
                            
                            # Cleanup NaNs
                            if pd.isna(val_solo): val_solo = 0.0
                            if pd.isna(val_rocha): val_rocha = 0.0
                            if pd.isna(val_coleta): val_coleta = 0
                            
                            # Optional Dates
                            d_start = row.get('Data_Inicio', None)
                            d_end = row.get('Data_Fim', None)
                            if pd.isna(d_start): d_start = None
                            if pd.isna(d_end): d_end = None
                            
                            os_id = lookup_os.get(os_val)
                            pricing_id = lookup_pricing.get(price_val)
                            
                            if os_id and pricing_id:
                                # Check for duplicates
                                c.execute("SELECT id FROM points WHERE name = ? AND service_order_id = ?", (point_name, os_id))
                                if c.fetchone():
                                    errors.append(f"Linha {index+1}: Ponto '{point_name}' já existe nesta O.S.")
                                else:
                                    c.execute("""
                                        INSERT INTO points (name, service_order_id, pricing_id, expected_depth, expected_rock_depth, expected_collection_count, expected_start_date, expected_end_date)
                                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                    """, (point_name, os_id, pricing_id, val_solo, val_rocha, val_coleta, d_start, d_end))
                                    success_count += 1
                            else:
                                reason = []
                                if not os_id: reason.append(f"OS '{os_val}' não encontrada")
                                if not pricing_id: reason.append(f"Preço '{price_val}' não encontrado")
                                errors.append(f"Linha {index+1}: {', '.join(reason)}")
                                
                        except Exception as e:
                            errors.append(f"Linha {index+1}: {e}")
                    
                    conn.commit()
                    conn.close()
                    
                    if success_count > 0:
                        st.success(f"✅ Importação concluída! {success_count} pontos adicionados.")
                        st.rerun()
                    
                    if errors:
                        with st.expander(f"⚠️ {len(errors)} erros não importados"):
                            for err in errors:
                                st.write(err)

        except Exception as e:
            st.error(f"Erro ao ler CSV: {e}")

# --- TAB 3: DELETE ---
with tab3:
    st.header("Gerenciar Pontos (Editar / Excluir)")
    
    conn = get_connection()
    df_all_points = pd.read_sql("SELECT id, name FROM points ORDER BY id DESC", conn)
    conn.close()
    
    if df_all_points.empty:
        st.info("Nenhum ponto cadastrado.")
    else:
        # Select Point to Manage
        point_to_manage_id = st.selectbox(
            "Selecione o Ponto:",
            df_all_points['id'].tolist(),
            format_func=lambda x: df_all_points[df_all_points['id'] == x]['name'].values[0]
        )
        
        if point_to_manage_id:
            # Fetch details
            conn = get_connection()
            # We need all fields to populate the edit form
            query_pt = "SELECT * FROM points WHERE id = ?"
            pt_data = pd.read_sql(query_pt, conn, params=(point_to_manage_id,)).iloc[0]
            conn.close()
            
            # --- EDIT FORM ---
            st.subheader(f"Editar: {pt_data['name']}")
            with st.form("form_edit_point", clear_on_submit=False): # No clear here, we want to see new values
                new_name = st.text_input("Nome do Ponto", value=pt_data['name'])
                
                # OS and Pricing Options
                # (Reusing valid lists logic, assuming they exist)
                cur_os_idx = 0
                if not df_os.empty:
                    try:
                        cur_os_idx = df_os[df_os['id'] == pt_data['service_order_id']].index[0]
                    except: pass
                
                new_os = st.selectbox(
                    "Ordem de Serviço", 
                    df_os['id'].tolist(), 
                    format_func=lambda x: df_os[df_os['id'] == x]['code'].values[0],
                    index=int(cur_os_idx) if not df_os.empty else 0
                )
                
                cur_pr_idx = 0
                if not df_pricing.empty:
                    try:
                        cur_pr_idx = df_pricing[df_pricing['id'] == pt_data['pricing_id']].index[0]
                    except: pass
                    
                new_pricing = st.selectbox(
                    "Tipo de Sondagem", 
                    df_pricing['id'].tolist(),
                    format_func=lambda x: df_pricing[df_pricing['id'] == x]['name'].values[0],
                    index=int(cur_pr_idx) if not df_pricing.empty else 0
                )

                c1, c2, c3 = st.columns(3)
                new_depth = c1.number_input("Metragem Solo (m)", min_value=0.0, value=float(pt_data['expected_depth'] if pt_data['expected_depth'] else 0.0), format="%.2f")
                new_rock = c2.number_input("Metragem Rocha (m)", min_value=0.0, value=float(pt_data['expected_rock_depth'] if pt_data['expected_rock_depth'] else 0.0), format="%.2f")
                new_coll = c3.number_input("Qtd. Coletas", min_value=0, step=1, value=int(pt_data['expected_collection_count'] if pt_data['expected_collection_count'] else 0))
                
                # Dates
                d_start_val = pd.to_datetime(pt_data['expected_start_date']).date() if pt_data['expected_start_date'] else None
                d_end_val = pd.to_datetime(pt_data['expected_end_date']).date() if pt_data['expected_end_date'] else None
                
                c4, c5 = st.columns(2)
                new_start = c4.date_input("Início Previsto", value=d_start_val, format="DD/MM/YYYY")
                new_end = c5.date_input("Fim Previsto", value=d_end_val, format="DD/MM/YYYY")

                col_save, col_del = st.columns([1, 4])
                saved = col_save.form_submit_button("💾 Salvar Alterações")
                
                if saved:
                    try:
                        conn = get_connection()
                        c = conn.cursor()
                        c.execute("""
                            UPDATE points 
                            SET name=?, service_order_id=?, pricing_id=?, expected_depth=?, expected_rock_depth=?, expected_collection_count=?, expected_start_date=?, expected_end_date=?
                            WHERE id=?
                        """, (new_name, new_os, new_pricing, new_depth, new_rock, new_coll, new_start, new_end, point_to_manage_id))
                        conn.commit()
                        conn.close()
                        st.success("Ponto atualizado com sucesso!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao atualizar: {e}")
            
            # --- DELETE ACTION (Outside form to avoid accidental submits) ---
            st.markdown("---")
            st.error("Zona de Perigo")
            if st.button(f"🗑️ Excluir Ponto '{pt_data['name']}'"):
                conn = get_connection()
                c = conn.cursor()
                # Delete related execution data first
                c.execute("DELETE FROM execution_data WHERE point_id = ?", (point_to_manage_id,))
                c.execute("DELETE FROM topography_data WHERE point_id = ?", (point_to_manage_id,))
                c.execute("DELETE FROM points WHERE id = ?", (point_to_manage_id,))
                conn.commit()
                conn.close()
                st.success("Ponto excluído!")
                st.rerun()

st.divider()
st.subheader("Pontos Cadastrados")
conn = get_connection()
try:
    query = """
        SELECT p.id, p.name, s.code as OS, pr.name as Tipo, p.expected_depth, p.status 
        FROM points p
        LEFT JOIN service_orders s ON p.service_order_id = s.id
        LEFT JOIN pricing pr ON p.pricing_id = pr.id
        ORDER BY p.id DESC
    """
    df_points = pd.read_sql(query, conn)
    st.dataframe(df_points, use_container_width=True)
except:
    st.error("Erro ao carregar lista de pontos.")
finally:
    conn.close()
