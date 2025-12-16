# Sistema de Controle de Sondagem e Medição

Sistema desenvolvido em Python e Streamlit para gestão de atividades de geotecnia.

## 🚀 Funcionalidades
- **Cadastro**: Ordens de Serviço, Tabela de Preços e Pontos de Sondagem.
- **Campo**: Registro de execução, coordenadas GPS, vegetação e picada.
- **Financeiro**: Acompanhamento de cronograma e faturamento (Previsto x Realizado).

## 📦 Instalação e Execução

1. Instale as dependências:
```bash
pip install streamlit pandas
```

2. Execute o sistema:
```bash
streamlit run src/Home.py
```

### 🔐 Credenciais Padrão
*   **Admin**:
    *   Usuário: `admin`
    *   Senha: `admin123`
*   **Operador**:
    *   Usuário: `operador`
    *   Senha: `1234`

## 🔮 Perguntas Frequentes (FAQ)

### O sistema é expansível?
**Sim!** O código é modular. Novos formulários, relatórios em PDF, gráficos avançados ou integrações com mapas podem ser adicionados criando novas páginas na pasta `pages/` ou novos componentes.

### Posso acessar remotamente?
**Sim!** Existem várias formas de hospedar:
1. **Streamlit Community Cloud** (Gratuito): Conecte ao seu GitHub e o app fica online em minutos.
2. **Servidor Privado (VPS/Cloud)**: Pode ser rodado em AWS, Azure ou intranet da empresa.
3. **Rede Local**: Se rodar na sua máquina, outros computadores na mesma rede Wi-Fi podem acessar pelo seu IP.

### Erro "PermissionError" ou Porta em uso?
Se aparecer um erro dizendo que a porta 8501 está em uso ou sem permissão, tente rodar especificando outra porta:
```bash
streamlit run src/Home.py --server.port 8503
```
