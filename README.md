# KENO AUTOMATION

Aplicativo desktop local para Windows, com interface HTML/CSS/JavaScript e motor Python.

## Requisitos
- Windows 10 ou 11
- Python 3.11 ou superior
- Git for Windows (para o módulo GitHub)

## Instalação
1. Baixe ou clone este repositório.
2. Abra PowerShell na pasta do projeto.
3. Execute: `Set-ExecutionPolicy -Scope Process Bypass`
4. Execute: `.\scripts\install.ps1`
5. Abra o aplicativo com `run.bat`.

O instalador cria um atalho na pasta Inicializar do Windows para abrir o KENO no login.

## Dados locais
Configurações e banco SQLite ficam em `%APPDATA%\KenoAutomation`. O banco não é versionado no GitHub.

## Configuração inicial
Abra Configurações no aplicativo:
- Caminho do repositório local clonado para consultar o status Git.
- Pasta de destino dos backups.
- Lista explícita de arquivos para incluir nos backups.

## Segurança
- O servidor web escuta somente em `127.0.0.1:8765`.
- A limpeza só considera arquivos individuais em pastas temporárias com mais de sete dias e exige confirmação.
- Nenhum backup é executado sem fontes configuradas.
- Nenhum arquivo pessoal é enviado ao GitHub.
- As credenciais do EduCare são armazenadas pelo `keyring` no cofre de credenciais do Windows; não são gravadas no repositório nem no `settings.json`.
- A automação do EduCare abre um navegador visível com Playwright e navega até Cadastro → Segurança → Acesso usuário. O usuário deve respeitar MFA/CAPTCHA quando solicitados.
- O módulo de programas só inicia executáveis presentes na lista permitida em `%APPDATA%\KenoAutomation\settings.json`.
- O organizador de arquivos é apenas uma tela informativa na versão 0.1.0; não move arquivos.

## Estado da versão
Base funcional: painel, métricas, biblioteca SQL local, status Git, prévia e confirmação de limpeza, backup ZIP, inicialização com Windows e primeiro fluxo assistido de navegação do EduCare.
