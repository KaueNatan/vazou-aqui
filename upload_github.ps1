#!/usr/bin/env pwsh
# Script para fazer upload automático para GitHub
# Simplifique o processo de deploy para Render

Write-Host "================================" -ForegroundColor Cyan
Write-Host "VAZOU AQUI - Git Upload Script" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se Git está instalado
try {
    git --version | Out-Null
} catch {
    Write-Host "❌ Git não está instalado!" -ForegroundColor Red
    Write-Host "Instale em: https://git-scm.com/download/win" -ForegroundColor Yellow
    exit 1
}

# Informações necessárias
Write-Host "Preencha as informações abaixo:" -ForegroundColor Yellow
Write-Host ""

$github_user = Read-Host "👤 Digite seu usuário GitHub"
if ([string]::IsNullOrWhiteSpace($github_user)) {
    Write-Host "❌ Usuário não pode estar vazio!" -ForegroundColor Red
    exit 1
}

$repo_name = Read-Host "📦 Nome do repositório (padrão: vazou-aqui)"
if ([string]::IsNullOrWhiteSpace($repo_name)) {
    $repo_name = "vazou-aqui"
}

Write-Host ""
Write-Host "Dados preenchidos:" -ForegroundColor Green
Write-Host "  Usuário: $github_user"
Write-Host "  Repositório: $repo_name"
Write-Host ""

$confirm = Read-Host "Confirmar? (s/n)"
if ($confirm -ne 's' -and $confirm -ne 'S') {
    Write-Host "Cancelado." -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Iniciando upload..." -ForegroundColor Cyan
Write-Host ""

# Executar comandos Git
try {
    Write-Host "1️⃣  Inicializando repositório local..." -ForegroundColor Yellow
    git init
    
    Write-Host "2️⃣  Adicionando arquivos..." -ForegroundColor Yellow
    git add .
    
    Write-Host "3️⃣  Criando commit..." -ForegroundColor Yellow
    git commit -m "Initial commit - Vazou Aqui Bot"
    
    Write-Host "4️⃣  Conectando ao repositório remoto..." -ForegroundColor Yellow
    $remote_url = "https://github.com/$github_user/$repo_name.git"
    git remote add origin $remote_url
    
    Write-Host "5️⃣  Renomeando branch..." -ForegroundColor Yellow
    git branch -M main
    
    Write-Host "6️⃣  Fazendo push para GitHub..." -ForegroundColor Yellow
    git push -u origin main
    
    Write-Host ""
    Write-Host "✅ Upload concluído com sucesso!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Próximas ações:" -ForegroundColor Cyan
    Write-Host "  1. Acesse: https://render.com" -ForegroundColor White
    Write-Host "  2. Clique: New → Web Service" -ForegroundColor White
    Write-Host "  3. Selecione seu repositório" -ForegroundColor White
    Write-Host "  4. Configure e deploy!" -ForegroundColor White
    Write-Host ""
    Write-Host "URL do seu repositório:" -ForegroundColor Yellow
    Write-Host "  $remote_url" -ForegroundColor Cyan
    Write-Host ""
    
} catch {
    Write-Host "❌ Erro durante o upload!" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host ""
    Write-Host "Dica: Verifique se:" -ForegroundColor Yellow
    Write-Host "  1. Você criou o repositório no GitHub" -ForegroundColor White
    Write-Host "  2. Seu usuário GitHub está correto" -ForegroundColor White
    Write-Host "  3. Você tem permissão para fazer push" -ForegroundColor White
    exit 1
}

Read-Host "Pressione Enter para sair"
