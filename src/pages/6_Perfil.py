import streamlit as st
from db import get_connection
from auth import require_auth, hash_password, check_credentials

st.set_page_config(page_title="Meu Perfil", page_icon="👤")

# Check Auth (Any logged user)
require_auth()

st.title("👤 Meu Perfil")

st.write(f"Usuário atual: **{st.session_state['username']}**")
st.write(f"Perfil: **{st.session_state['user_role']}**")

st.divider()

st.subheader("🔑 Alterar Senha")

with st.form("change_pass_form"):
    current_pass = st.text_input("Senha Atual", type="password")
    new_pass = st.text_input("Nova Senha", type="password")
    confirm_pass = st.text_input("Confirmar Nova Senha", type="password")
    
    submitted = st.form_submit_button("Atualizar Senha")
    
    if submitted:
        if new_pass != confirm_pass:
            st.error("A nova senha e a confirmação não conferem.")
        elif not current_pass:
            st.warning("Digite a senha atual.")
        else:
            # Verify old password
            if check_credentials(st.session_state['username'], current_pass):
                try:
                    conn = get_connection()
                    c = conn.cursor()
                    new_hash = hash_password(new_pass)
                    c.execute("UPDATE users SET password_hash = ? WHERE username = ?", (new_hash, st.session_state['username']))
                    conn.commit()
                    conn.close()
                    st.success("Senha atualizada com sucesso!")
                except Exception as e:
                    st.error(f"Erro ao atualizar: {e}")
            else:
                st.error("Senha atual incorreta.")
