"""
Configuração alternativa para produção com suporte a variáveis de ambiente
Use isso se quiser mais controle em produção (Render/Oracle)
"""
import os
from dotenv import load_dotenv
from app import app

load_dotenv()

DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
PORT = int(os.getenv('PORT', 5000))
HOST = os.getenv('HOST', '0.0.0.0')

if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=DEBUG)
