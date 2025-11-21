#!/bin/bash
# Script para deploy automático no Oracle Cloud

echo "======================================"
echo "VAZOU AQUI - Setup Automático Oracle"
echo "======================================"
echo ""

# Atualizar sistema
echo "Atualizando sistema..."
sudo apt update
sudo apt upgrade -y

# Instalar dependências
echo "Instalando Python e Git..."
sudo apt install -y python3-venv python3-pip git npm curl

# Clonar repositório
echo "Clonando repositório..."
read -p "Digite seu usuário GitHub: " GITHUB_USER
git clone https://github.com/$GITHUB_USER/vazou-aqui.git
cd vazou-aqui

# Setup Python
echo "Configurando Python..."
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup PM2
echo "Instalando PM2..."
sudo npm install -g pm2

# Iniciar aplicação
echo "Iniciando aplicação..."
pm2 start "gunicorn app:app -b 0.0.0.0:5000" --name "vazou-aqui"
pm2 startup
pm2 save

# Firewall
echo "Configurando firewall..."
sudo ufw allow 5000
sudo ufw enable -y

# Obter IP
echo ""
echo "======================================"
echo "✅ SETUP COMPLETO!"
echo "======================================"
hostname -I | awk '{print "URL: http://" $1 ":5000"}'
echo ""
echo "Seu app está rodando 24/7!"
