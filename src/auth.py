import hashlib
import streamlit as st
import pandas as pd
from db import get_connection

def hash_password(password):
    """Retorna o hash SHA256 da senha."""
    return hashlib.sha256(password.encode()).hexdigest()

def check_credentials(username, password):
    """Verifica usuário e senha no banco de dados. Retorna o role se válido, ou None."""
    conn = get_connection()
    c = conn.cursor()
    pwd_hash = hash_password(password)
    
    c.execute("SELECT role FROM users WHERE username = ? AND password_hash = ?", (username, pwd_hash))
    result = c.fetchone()
    conn.close()
    
    if result:
        return result[0]
    return None

def login():
    """Renderiza o formulário de login na sidebar ou página principal."""
    # Inject JS to set lang="pt-BR"
    import streamlit.components.v1 as components
    components.html("""
        <script>
            function setLanguage() {
                try {
                    var doc = window.parent.document;
                    if (doc.documentElement.lang !== 'pt-BR') {
                        doc.documentElement.lang = 'pt-BR';
                        doc.documentElement.setAttribute("lang", "pt-BR");
                    }
                } catch (e) {
                    console.error("Error setting language:", e);
                }
            }
            // Run immediately
            setLanguage();
            // Run periodically to ensure it stays set if Streamlit re-renders
            setInterval(setLanguage, 1000);
        </script>
    """, height=0, width=0)

    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
        st.session_state["user_role"] = None
        st.session_state["username"] = None

    if not st.session_state["logged_in"]:
        st.title("🔐 Acesso ao Sistema")
        with st.form("login_form"):
            user = st.text_input("Usuário")
            pwd = st.text_input("Senha", type="password")
            submitted = st.form_submit_button("Entrar")
            
            if submitted:
                role = check_credentials(user, pwd)
                if role:
                    st.session_state["logged_in"] = True
                    st.session_state["user_role"] = role
                    st.session_state["username"] = user
                    st.success(f"Bem-vindo, {user}!")
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")
        return False
    else:
        # Sidebar com info do usuário e logout
        with st.sidebar:
            st.write(f"👤 **{st.session_state['username']}** ({st.session_state['user_role']})")
            if st.button("Sair"):
                st.session_state["logged_in"] = False
                st.session_state["user_role"] = None
                st.session_state["username"] = None
                st.rerun()
        return True

def require_auth(allowed_roles=None):
    """
    Verifica se o usuário está logado e tem permissão.
    allowed_roles: Lista de roles permitidos (ex: ['admin', 'operator']). Se None, permite qualquer logado.
    """
    if not login():
        st.stop() # Para a execução da página se não estiver logado
    
    if allowed_roles:
        if st.session_state["user_role"] not in allowed_roles:
            st.error("🚫 Acesso Negado. Você não tem permissão para acessar esta página.")
            st.stop()
