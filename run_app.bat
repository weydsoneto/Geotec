@echo off
echo Iniciando Geotech System...
echo Pressione Ctrl+C para parar.
streamlit run src/Home.py --server.port 8503 --server.address 0.0.0.0
pause
