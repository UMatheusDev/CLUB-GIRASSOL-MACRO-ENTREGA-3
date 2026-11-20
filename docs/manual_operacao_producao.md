# Manual de operação e recuperação — Club Girassol

**Ambiente:** PC único com Windows, operação offline-first.
**Produção:** Waitress na porta `5050`, servindo API + build React.

---

## 1. Visão geral

| Componente | Caminho / porta |
|---|---|
| Backend Flask | `backend/` · http://127.0.0.1:5050 |
| Frontend compilado | `frontend/dist` (servido pelo Flask em produção) |
| Banco SQLite | `backend/instance/club_girassol.db` |
| Fotos | `storage/products/` |
| Backups locais | `backups/` (mantém 3 manuais/automáticos + segurança) |
| Quarentena de migração | `backend/instance/quarentena_legado/` |
| Logs do servidor | `backend/instance/club_girassol_waitress*.log` |

O navegador **não** acessa outra porta em produção: tudo fica em `http://127.0.0.1:5050`.

---

## 2. Primeiro setup de produção

```powershell
# 1) Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 2) Chaves fortes (copie a saída para backend/.env, que não é versionado)
flask --app run.py generate-secrets

# 3) Frontend
cd ..\frontend
npm install
npm run build
```

Conteúdo mínimo esperado de `backend/.env` (além das chaves geradas):

```env
FLASK_ENV=development
SECRET_KEY=<chave-forte>
JWT_SECRET_KEY=<chave-forte>
FLASK_HOST=127.0.0.1
FLASK_PORT=5050
WAITRESS_THREADS=8
```

> O ponto de entrada `backend/wsgi.py` força `APP_ENV=production` e recusa iniciar se
> `SECRET_KEY`/`JWT_SECRET_KEY` estiverem no padrão, vazias ou com menos de 32 caracteres.
> `FLASK_ENV=development` no `.env` serve apenas para o servidor de desenvolvimento (`run.py`).

---

## 3. Iniciar, abrir e parar

**Iniciar (recomendado):**
```powershell
scripts\windows\Iniciar_Club_Girassol.bat
```
ou
```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\iniciar_club_girassol.ps1
```
O script valida o ambiente, inicia o Waitress em segundo plano, aguarda `/api/health` e abre o navegador.

**Parar:**
```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\parar_club_girassol.ps1
```
Ele encerra somente o processo do Club Girassol na porta 5050; se a porta pertencer a outro processo, recusa.

**Login inicial:** `admin` / `123456` — **troque imediatamente** (seção 4).

---

## 4. Trocar a senha do administrador

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
flask --app run.py change-admin-password
```

- A senha é solicitada de forma oculta e com confirmação; não fica no histórico.
- Requisitos: mínimo de **10 caracteres**, contendo letras e números.
- Para outro usuário: `--username <nome>` (hoje só existe o admin).
- A senha do banco de teste pré-migração continua no backup; não é afetada.
- Prefira parar o servidor antes de alterar a senha e reiniciá-lo depois.

---

## 5. Google Drive (backup em nuvem opcional)

1. Google Cloud → ativar **Google Drive API** e configurar consentimento OAuth.
2. Criar cliente OAuth **Desktop app** e baixar o `client_secret.json`.
3. Criar uma pasta no Drive; copiar o ID da URL (`.../folders/<ID>`).
4. Em `backend/.env`, configurar:
```env
GOOGLE_DRIVE_FOLDER_ID=<id-da-pasta>
GOOGLE_DRIVE_TOKEN_FILE=instance/google_drive_token.json
GOOGLE_DRIVE_CREDENTIALS_FILE=credentials/service_account.json
GOOGLE_DRIVE_AUTO_SYNC=false
GOOGLE_DRIVE_SYNC_ON_STARTUP=false
GOOGLE_DRIVE_INTERVAL_SECONDS=600
```
5. Gerar o token (abre o navegador):
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
flask --app run.py google-drive-auth --client-secrets "C:\caminho\client_secret.json"
```
6. Reiniciar o servidor e usar **Backups → Sincronização em Nuvem → Sincronizar agora**.

Alternativa: service account em `backend/credentials/service_account.json`, com a pasta do Drive compartilhada com o e-mail da service account.

**Regras:** o banco local é a fonte da verdade; falhas de rede só registram erro/status. O banco e fotos são enviados de forma diferencial; fotos órfãs de quarentena nunca são sincronizadas.

---

## 6. Backups e restauração

**Tela:** `http://127.0.0.1:5050/backups`

- **Gerar Backup Agora:** cria cópia online do SQLite em `backups/`.
- Retenção: 3 backups manuais/automáticos; backups `seguranca_pre_restore_*.db` são preservados.
- **Restaurar banco:** requer digitar `RESTAURAR`; antes de substituir, o sistema cria o backup de segurança e valida o arquivo com `PRAGMA integrity_check`.
- **CLI / tarefa diária:**
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
flask --app run.py backup-db --diario
```

### Recuperação de desastre
1. Pare o servidor.
2. Copie o backup desejado de `backups/` para uma pasta temporária.
3. Inicie o servidor e use **Backups → Restaurar banco** enviando o `.db`.
4. Se a interface não abrir, restaure manualmente:
   ```powershell
   Copy-Item backups\<backup>.db backend\instance\club_girassol.db -Force
   ```
   (faça uma cópia do banco atual antes).
5. Abra `/api/health`, faça login e confira Dashboard/Relatórios.

---

## 7. Quarentena da migração

- `backend/instance/quarentena_legado/registros_quarentena.json` e `.csv`: 4 vendas
  (R$ 286,00) que não entraram no banco (3 órfãs + 1 duplicada).
- `backend/instance/quarentena_legado/fotos_orfas/`: 9 fotos sem vínculo, fora de
  `storage/products` (não vão para o Google Drive).
- `backend/instance/quarentena_legado/relatorio_sensivel_migracao.json`: contém nomes
  e CPFs provisórios — **nunca versionar nem compartilhar**.
- `migracao_aplicada.json`: marcador de idempotência; impede reaplicar a migração.

---

## 8. Tarefas automáticas do Windows

O script **não é executado automaticamente**; rode quando quiser registrar as tarefas:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\instalar_tarefas_windows.ps1
```

Cria/atualiza (idempotente):
- `ClubGirassol-Iniciar`: inicia o servidor no logon do usuário.
- `ClubGirassol-BackupDiario`: `flask backup-db --diario` todos os dias às 03:00
  (ajuste com `-BackupTime "04:00"`).

Para remover:
```powershell
Unregister-ScheduledTask -TaskName "ClubGirassol-Iniciar" -Confirm:$false
Unregister-ScheduledTask -TaskName "ClubGirassol-BackupDiario" -Confirm:$false
```

---

## 9. Diagnóstico rápido

| Sintoma | Verificação |
|---|---|
| Página não abre | `Get-NetTCPConnection -LocalPort 5050`; ver logs `backend/instance/club_girassol_waitress.err.log` |
| Login falha | Use `flask change-admin-password`; confira se o banco é o migrado |
| PDF sem dados | Relatórios → período; confira `/api/relatorios` |
| Google Drive desconfigurado | Preencha `GOOGLE_DRIVE_FOLDER_ID` e gere o token |
| Porta ocupada | `parar_club_girassol.ps1`; não encerre processos desconhecidos |

**Nunca** apague `backend/instance/` sem backup; ele contém banco, token OAuth, manifesto
do Drive e quarentena.

---

## 10. Notas de segurança e licenças

- `.env`, banco, backups, fotos, tokens e quarentena são ignorados pelo Git.
- Senhas nunca devem aparecer em scripts/histórico; use o comando interativo.
- Tipografia: **Plus Jakarta Sans** e **JetBrains Mono**, ambas SIL Open Font
  License, servidas localmente via `@fontsource-variable` (sem CDN).
- O Google Drive é uma camada adicional; o banco local continua sendo a fonte da verdade.
