import streamlit as st
import pandas as pd
from db import get_connection
from auth import require_auth, hash_password

st.set_page_config(page_title="Gestão de Usuários", page_icon="👥")

# SECURITY CHECK (Admin Only)
require_auth(['admin'])

st.title("👥 Gestão de Usuários")

tab1, tab2 = st.tabs(["➕ Novo Usuário", "🗑️ Excluir Usuário"])

# --- NEW USER ---
with tab1:
    st.header("Cadastrar Novo Usuário")
    with st.form("new_user_form"):
        new_user = st.text_input("Nome de Usuário (Login)")
        new_pass = st.text_input("Senha", type="password")
        new_role = st.selectbox(
            "Perfil de Acesso", 
            ["admin", "operator_execution", "operator_topography"], 
            format_func=lambda x: {
                "admin": "Administrador (Acesso Total)",
                "operator_execution": "Operador de Execução (Campo)",
                "operator_topography": "Operador de Topografia"
            }.get(x, x)
        )
        
        submitted = st.form_submit_button("Criar Usuário")
        
        if submitted:
            if new_user and new_pass:
                conn = get_connection()
                c = conn.cursor()
                try:
                    # Check if exists
                    c.execute("SELECT id FROM users WHERE username = ?", (new_user,))
                    if c.fetchone():
                        st.error("Este nome de usuário já existe.")
                    else:
                        pwd_hash = hash_password(new_pass)
                        c.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", 
                                  (new_user, pwd_hash, new_role))
                        conn.commit()
                        st.success(f"Usuário '{new_user}' criado com sucesso!")
                except Exception as e:
                    st.error(f"Erro ao criar usuário: {e}")
                finally:
                    conn.close()
            else:
                st.warning("Preencha usuário e senha.")

# --- DELETE USER ---
with tab2:
    st.header("Excluir Usuários")
    
    conn = get_connection()
    df_users = pd.read_sql("SELECT id, username, role FROM users", conn)
    conn.close()
    
    st.dataframe(df_users, use_container_width=True)
    
    users_to_delete = st.multiselect(
        "Selecione usuários para excluir:",
        df_users['username'].tolist()
    )
    
    if st.button("🗑️ Excluir Selecionados", type="primary"):
        if users_to_delete:
            if st.session_state['username'] in users_to_delete:
                st.error("Você não pode excluir a si mesmo enquanto está logado!")
            else:
                conn = get_connection()
                try:
                    c = conn.cursor()
                    placeholders = ','.join('?' for _ in users_to_delete)
                    c.execute(f"DELETE FROM users WHERE username IN ({placeholders})", tuple(users_to_delete))
                    conn.commit()
                    st.success("Usuários excluídos!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro: {e}")
                finally:
                    conn.close()
