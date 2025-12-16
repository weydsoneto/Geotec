import streamlit as st
import pandas as pd
from db import get_connection
from auth import require_auth
import io

st.set_page_config(page_title="Relatórios", page_icon="📊")

# SECURITY CHECK (Admin only)
require_auth(['admin'])

st.title("📊 Relatórios e Exportação")

st.markdown("Exporte os dados consolidados do sistema para CSV.")

conn = get_connection()
df_os = pd.read_sql("SELECT id, code FROM service_orders", conn)
conn.close()

if df_os.empty:
    st.info("Nenhuma O.S. cadastrada.")
else:
    # Filter by OS or All
    selected_os_id = st.selectbox(
        "Selecione a Ordem de Serviço (ou Todas)", 
        [0] + df_os['id'].tolist(),
        format_func=lambda x: "Todas" if x == 0 else df_os[df_os['id']==x]['code'].values[0]
    )
    
    if st.button("Gerar Relatório CSV"):
        with st.spinner("Gerando relatório..."):
            try:
                conn = get_connection()
                
                # Base Query
                query = """
                    SELECT 
                        s.code as "O.S.",
                        s.client as "Cliente",
                        p.name as "Ponto",
                        pr.name as "Tipo Sondagem",
                        p.status as "Status",
                        
                        -- METADATA
                        p.expected_start_date as "Inicio Previsto",
                        p.expected_end_date as "Fim Previsto",
                        e_data.execution_date as "Data Execução",
                        
                        -- PREDICTED METRICS
                        p.expected_depth as "Solo Previsto (m)",
                        p.expected_rock_depth as "Rocha Prevista (m)",
                        p.expected_collection_count as "Coletas Previstas",
                        
                        -- REALIZED METRICS
                        e_data.drilled_depth as "Solo Executado (m)",
                        e_data.rock_depth as "Rocha Executada (m)",
                        e_data.collection_count as "Coletas Executadas",
                        
                        -- TOPOGRAPHY
                        t.latitude as "Latitude",
                        t.longitude as "Longitude",
                        t.vegetation_type as "Vegetação",
                        t.has_trail as "Teve Picada?",
                        t.trail_meters as "Metragem Picada",
                        
                        -- PRICES
                        pr.install_price as "Preço Instalação",
                        pr.meter_price as "Preço Solo/m",
                        pr.rock_price as "Preço Rocha/m",
                        pr.collection_price as "Preço Coleta/un"
                        
                    FROM points p
                    LEFT JOIN service_orders s ON p.service_order_id = s.id
                    LEFT JOIN pricing pr ON p.pricing_id = pr.id
                    LEFT JOIN execution_data e_data ON p.id = e_data.point_id
                    LEFT JOIN topography_data t ON p.id = t.point_id
                """
                
                if selected_os_id != 0:
                    query += f" WHERE p.service_order_id = {selected_os_id}"
                
                df_report = pd.read_sql(query, conn)
                conn.close()
                
                # CALCULATIONS (Pandas is better for this than complex SQL)
                def calc_financials(row):
                    # Predicted
                    pred_solo = row['Solo Previsto (m)'] if pd.notnull(row['Solo Previsto (m)']) else 0
                    pred_rock = row['Rocha Prevista (m)'] if pd.notnull(row['Rocha Prevista (m)']) else 0
                    pred_coll = row['Coletas Previstas'] if pd.notnull(row['Coletas Previstas']) else 0
                    
                    val_pred = (row['Preço Instalação'] + 
                               (row['Preço Solo/m'] * pred_solo) + 
                               (row['Preço Rocha/m'] * pred_rock) + 
                               (row['Preço Coleta/un'] * pred_coll))
                    
                    # Realized (only if executed)
                    val_real = 0.0
                    if pd.notnull(row['Data Execução']):
                        real_solo = row['Solo Executado (m)'] if pd.notnull(row['Solo Executado (m)']) else 0
                        real_rock = row['Rocha Executada (m)'] if pd.notnull(row['Rocha Executada (m)']) else 0
                        real_coll = row['Coletas Executadas'] if pd.notnull(row['Coletas Executadas']) else 0
                        
                        val_real = (row['Preço Instalação'] + 
                                   (row['Preço Solo/m'] * real_solo) + 
                                   (row['Preço Rocha/m'] * real_rock) + 
                                   (row['Preço Coleta/un'] * real_coll))
                                   
                    return pd.Series([val_pred, val_real])

                if not df_report.empty:
                    df_report[['Valor Previsto (R$)', 'Valor Realizado (R$)']] = df_report.apply(calc_financials, axis=1)
                    df_report['Saldo (R$)'] = df_report['Valor Previsto (R$)'] - df_report['Valor Realizado (R$)']
                    
                    # EXPORT TO CSV (Universal, no extra libs needed)
                    csv_data = df_report.to_csv(index=False, sep=';', decimal=',').encode('utf-8-sig') # Portuguese friendly format
                    
                    st.success(f"Relatório gerado! {len(df_report)} registros encontrados.")
                    st.download_button(
                        label="⬇️ Baixar Relatório (.csv)",
                        data=csv_data,
                        file_name="relatorio_sondagem.csv",
                        mime="text/csv"
                    )
                else:
                    st.warning("Nenhum dado encontrado para os filtros selecionados.")
                    
            except Exception as e:
                st.error(f"Erro ao gerar relatório: {e}")
