import streamlit as st
import pandas as pd
from db import get_connection
from auth import require_auth

st.set_page_config(page_title="Configuração", page_icon="⚙️")

# SECURITY CHECK
require_auth(['admin'])

st.title("⚙️ Configuração e Cadastros Básicos")

tab1, tab2 = st.tabs(["📋 Ordens de Serviço (O.S.)", "💲 Tabela de Preços"])

# --- TAB 1: SERVICE ORDERS ---
with tab1:
    st.header("Gerenciar Ordens de Serviço")
    
    with st.form("form_os", clear_on_submit=True):
        col1, col2 = st.columns(2)
        code = col1.text_input("Código da O.S.", placeholder="Ex: OS-2023-001")
        client = col2.text_input("Cliente", placeholder="Nome do Cliente")
        start_date = st.date_input("Data de Início", format="DD/MM/YYYY")
        description = st.text_area("Descrição / Observações")
        
        submitted_os = st.form_submit_button("Salvar O.S.")
        
        if submitted_os:
            if code and client:
                try:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO service_orders (code, client, start_date, description)
                        VALUES (?, ?, ?, ?)
                    """, (code, client, start_date, description))
                    conn.commit()
                    conn.close()
                    st.success(f"O.S. {code} cadastrada com sucesso!")
                except Exception as e:
                    st.error(f"Erro ao salvar: {e}")
            else:
                st.warning("Preencha o Código e o Cliente.")

    st.divider()
    st.subheader("O.S. Cadastradas")
    conn = get_connection()
    df_os = pd.read_sql("SELECT * FROM service_orders ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df_os, use_container_width=True)

    st.divider()
    st.subheader("Gerenciar O.S. (Editar / Excluir)")
    
    os_to_edit = st.selectbox(
        "Selecione a O.S. para Editar/Excluir", 
        [None] + df_os['id'].tolist(), 
        format_func=lambda x: "Selecione..." if x is None else f"{df_os[df_os['id']==x]['code'].values[0]}"
    )

    if os_to_edit:
        os_data = df_os[df_os['id'] == os_to_edit].iloc[0]
        
        with st.form("edit_os_form"):
            new_code = st.text_input("Código", value=os_data['code'])
            new_client = st.text_input("Cliente", value=os_data['client'])
            
            curr_date = pd.to_datetime(os_data['start_date']).date() if os_data['start_date'] else None
            new_date = st.date_input("Data Início", value=curr_date, format="DD/MM/YYYY")
            new_desc = st.text_area("Descrição", value=os_data['description'])
            
            c_save, c_del = st.columns([1,4])
            if c_save.form_submit_button("💾 Atualizar O.S."):
                try:
                    conn = get_connection()
                    c = conn.cursor()
                    c.execute("UPDATE service_orders SET code=?, client=?, start_date=?, description=? WHERE id=?",
                              (new_code, new_client, new_date, new_desc, os_to_edit))
                    conn.commit()
                    conn.close()
                    st.success("O.S. atualizada!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro: {e}")

        # Delete outside form
        with st.expander("🗑️ Excluir esta O.S."):
            st.warning("Atenção: Excluir a O.S. pode apagar todos os pontos vinculados!")
            if st.button("Confirmar Exclusão da O.S."):
                conn = get_connection()
                try:
                    c = conn.cursor()
                    # Delete Points first? Or rely on Cascade? SQLite needs PRAGMA foreign_keys = ON usually.
                    # Safest to delete points manually or let error happen if restricted.
                    # Implementing logical cascade check
                    c.execute("DELETE FROM points WHERE service_order_id = ?", (os_to_edit,))
                    c.execute("DELETE FROM service_orders WHERE id = ?", (os_to_edit,))
                    conn.commit()
                    st.success("O.S. excluída!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro: {e}")
                finally:
                    conn.close()

# --- TAB 2: PRICING ---
with tab2:
    st.header("Tabela de Preços de Sondagem")
    
    with st.form("form_pricing", clear_on_submit=True):
        name = st.text_input("Nome do Item", placeholder="Ex: Sondagem SPT, Rotativa em Rocha")
        c1, c2 = st.columns(2)
        install_price = c1.number_input("Preço de Instalação (R$)", min_value=0.0, format="%.2f")
        meter_price = c2.number_input("Preço por Metro de Solo (R$)", min_value=0.0, format="%.2f")
        
        c3, c4 = st.columns(2)
        rock_price = c3.number_input("Preço por Metro de Rocha (R$)", min_value=0.0, format="%.2f")
        collection_price = c4.number_input("Preço por Coleta (R$)", min_value=0.0, format="%.2f")
        
        description = st.text_area("Descrição do Item")
        
        submitted_pricing = st.form_submit_button("Salvar Preço")
        
        if submitted_pricing:
            if name:
                try:
                    conn = get_connection()
                    c = conn.cursor()
                    c.execute("""
                        INSERT INTO pricing (name, install_price, meter_price, rock_price, collection_price, description)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (name, install_price, meter_price, rock_price, collection_price, description))
                    conn.commit()
                    conn.close()
                    st.success(f"Item {name} salvo!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao salvar: {e}")
            else:
                st.warning("O nome do item é obrigatório.")

    st.divider()
    st.subheader("Itens de Preço Cadastrados")
    conn = get_connection()
    df_prices = pd.read_sql("SELECT * FROM pricing ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df_prices, use_container_width=True)
    
    st.divider()
    st.subheader("Gerenciar Preços (Editar / Excluir)")
    
    price_to_edit = st.selectbox(
        "Selecione o Item para Editar/Excluir", 
        [None] + df_prices['id'].tolist(), 
        format_func=lambda x: "Selecione..." if x is None else f"{df_prices[df_prices['id']==x]['name'].values[0]}"
    )
    
    if price_to_edit:
        pr_data = df_prices[df_prices['id'] == price_to_edit].iloc[0]
        
        with st.form("edit_price_form"):
            new_p_name = st.text_input("Nome", value=pr_data['name'])
            
            c1, c2 = st.columns(2)
            new_inst = c1.number_input("Instalação (R$)", value=float(pr_data['install_price']), format="%.2f")
            new_met = c2.number_input("Solo/m (R$)", value=float(pr_data['meter_price']), format="%.2f")
            
            c3, c4 = st.columns(2)
            new_rock = c3.number_input("Rocha/m (R$)", value=float(pr_data['rock_price'] if pr_data['rock_price'] else 0.0), format="%.2f")
            new_coll = c4.number_input("Coleta/un (R$)", value=float(pr_data['collection_price']), format="%.2f")
            
            new_p_desc = st.text_area("Descrição", value=pr_data['description'])
            
            if st.form_submit_button("💾 Atualizar Preço"):
                conn = get_connection()
                c = conn.cursor()
                c.execute("""
                    UPDATE pricing 
                    SET name=?, install_price=?, meter_price=?, rock_price=?, collection_price=?, description=?
                    WHERE id=?
                """, (new_p_name, new_inst, new_met, new_rock, new_coll, new_p_desc, price_to_edit))
                conn.commit()
                conn.close()
                st.success("Item atualizado!")
                st.rerun()

        with st.expander("🗑️ Excluir este Item"):
             if st.button("Confirmar Exclusão do Item"):
                try:
                    conn = get_connection()
                    c = conn.cursor()
                    c.execute("DELETE FROM pricing WHERE id = ?", (price_to_edit,))
                    conn.commit()
                    conn.close()
                    st.success("Item excluído!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro (Item pode estar em uso): {e}")
