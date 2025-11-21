@echo off
REM Script para inicializar Git e fazer push automático
REM Abra este arquivo em PowerShell (como Admin)

echo ======================================
echo VAZOU AQUI - Git Setup Automatico
echo ======================================
echo.

echo Passo 1: Inicializando repositório...
git init
git add .
git commit -m "Initial commit - Vazou Aqui Bot"

echo.
echo ======================================
echo IMPORTANTE - LEIA:
echo ======================================
echo.
echo Você precisa:
echo 1. Criar um repositório no GitHub: https://github.com/new
echo 2. Dar o nome: vazou-aqui
echo 3. Escolher PÚBLICO
echo 4. NÃO inicializar com README
echo 5. Copiar o comando: git remote add origin ...
echo.
echo Depois, execute aqui:
echo git remote add origin https://github.com/SEU-USUARIO/vazou-aqui.git
echo git branch -M main
echo git push -u origin main
echo.
pause
