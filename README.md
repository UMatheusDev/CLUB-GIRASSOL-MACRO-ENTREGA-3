# Club Girassol

Sistema de gestão para brechó com consignação de roupas e acessórios.

> **Estado atual:** sistema funcional com autenticação, consignantes, peças, PDV,
> relatórios/PDF, backups e ambiente de demonstração com dados fictícios.

## Demonstração local para avaliação

Para testar o sistema sem depender de servidor externo, baixe o pacote do seu sistema:

- **Windows 10/11 x64:** [ClubGirassol_Demo_Local_Windows.zip](https://github.com/UMatheusDev/CLUB-GIRASSOL-MACRO-ENTREGA-3/releases/download/demo-local-v1/ClubGirassol_Demo_Local_Windows.zip)
- **macOS Apple Silicon:** [ClubGirassol_Demo_macOS_arm64.zip](https://github.com/UMatheusDev/CLUB-GIRASSOL-MACRO-ENTREGA-3/releases/download/demo-local-v1/ClubGirassol_Demo_macOS_arm64.zip)
- **macOS Intel:** [ClubGirassol_Demo_macOS_x64.zip](https://github.com/UMatheusDev/CLUB-GIRASSOL-MACRO-ENTREGA-3/releases/download/demo-local-v1/ClubGirassol_Demo_macOS_x64.zip)

Extraia o ZIP e execute:

- Windows: `Iniciar_Club_Girassol_Demo.bat`
- macOS: clique com o botão direito em `Iniciar_Club_Girassol_Demo.command` e escolha **Abrir**

O sistema abre em `http://127.0.0.1:5050` com o login **professor / professor123**.
Não é necessário instalar Python, Node.js ou banco de dados. Todos os dados são fictícios.

## Stack

| Camada | Tecnologia |
| --- | --- |
| Frontend | React + TypeScript + Vite + Tailwind CSS + React Router |
| Backend | Python + Flask + API REST + SQLAlchemy + Alembic |
| Banco | SQLite (camada SQLAlchemy, preparada para PostgreSQL) |
| Fotos | Armazenamento local (`storage/products`) |

## Estrutura

```
ClubGirassol/
├── backend/
│   ├── app/
│   │   ├── api/            # blueprints e rotas REST
│   │   ├── core/           # núcleo da aplicação (reservado)
│   │   ├── models/         # modelos SQLAlchemy
│   │   ├── repositories/   # acesso a dados
│   │   ├── services/       # regras de negócio
│   │   └── utils/
│   ├── migrations/         # Alembic
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── lib/
│   │   └── pages/
│   └── .env.example
├── docs/
├── storage/products/       # fotos locais (não versionadas)
├── backups/                # backups (não versionados)
├── dev.ps1                 # inicia backend + frontend em desenvolvimento
├── .gitignore
└── README.md
```

## Requisitos

- Python 3.11+ (testado com 3.14.4)
- Node.js 20+ (testado com 24.15.0)
- npm 10+ (testado com 11.12.1)

## Desenvolvimento (um único comando)

Com o ambiente já preparado (seções Backend e Frontend abaixo), inicie tudo a partir
da raiz do projeto:

```powershell
.\dev.ps1
```

O script valida `backend\.venv\Scripts\Activate.ps1` e `frontend\node_modules` e abre
**duas janelas PowerShell** independentes:

| Janela | Comando | Endereço |
| --- | --- | --- |
| Backend | ativa o `.venv` e executa `python run.py` | http://127.0.0.1:5050 |
| Frontend | `npm run dev` (Vite) | http://localhost:5173 |

- O backend sobe em modo desenvolvimento (`FLASK_ENV=development`, `DEBUG=True`),
  lendo `FLASK_HOST` e `FLASK_PORT` do `backend/.env`.
- O Vite faz proxy de `/api` e `/storage` para `http://127.0.0.1:5050`.
- Feche as duas janelas para encerrar os servidores.
- Se a política de execução bloquear o script pai:
  `powershell -ExecutionPolicy Bypass -File .\dev.ps1`.
- Se o servidor de produção (Waitress) estiver usando a porta 5050, pare-o antes.

## Backend (preparação)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env   # ajuste SECRET_KEY
```

Para iniciar apenas o backend manualmente (o `.\dev.ps1` já faz isso):

```powershell
python run.py
```

- API: http://127.0.0.1:5050
- Health check: `GET http://127.0.0.1:5050/api/health`

> A porta padrão é **5050** para não conflitar com o sistema antigo, que ocupa a 5000.

Testes e migrações:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe revision -m "descricao"   # quando houver modelagem aprovada
```

## Frontend (preparação)

```powershell
cd frontend
npm install
```

Para iniciar apenas o frontend manualmente (o `.\dev.ps1` já faz isso):

```powershell
npm run dev
```

- App: http://localhost:5173
- O Vite faz proxy de `/api` para `http://127.0.0.1:5050`.
- Build de produção: `npm run build` · Lint: `npm run lint`

## Variáveis de ambiente

- Backend: copie `backend/.env.example` para `backend/.env` (nunca versione o `.env`).
- Frontend: copie `frontend/.env.example` para `frontend/.env` se precisar apontar
  `VITE_API_URL` para outra origem. Em desenvolvimento o proxy já resolve.

## Regras do projeto

- O sistema antigo (Flask/SQLite/fotos/backups de produção) **não é acessado nem
  modificado** por este projeto.
- Nenhum dado real é migrado ou usado nos testes de demonstração.
- Sem segredos no código: credenciais apenas via `.env`.

## Ambiente de Demonstração / Dados Fictícios

Para testar o sistema sem acessar dados reais, gere um banco SQLite local separado e
populado apenas com dados fictícios.

### Windows

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\seed_dados_ficticios.py --db-path ..\club_girassol_demo.db
```

### Linux / Termux

```bash
cd backend
python scripts/seed_dados_ficticios.py --db-path ../club_girassol_demo.db
```

O script:

- exige explicitamente `--db-path`;
- recusa qualquer caminho dentro de `backend/instance/` e o banco de produção;
- cria o schema atual no arquivo de demonstração, se necessário;
- limpa apenas as tabelas de dados desse arquivo;
- insere **6 consignantes**, **24 peças**, **5 vendas**, itens e pagamentos fictícios;
- cria o login de demonstração **professor / professor123**.

Para iniciar o sistema apontando para esse banco, configure no `backend/.env`:

```env
DATABASE_URL=sqlite:///../club_girassol_demo.db
```

Depois execute o backend normalmente (`python run.py` ou `.\dev.ps1`). O arquivo
`club_girassol_demo.db` é ignorado pelo Git e pode ser apagado a qualquer momento
para reiniciar a demonstração. Nenhuma foto real de cliente é utilizada pelo seed.

## Aplicação Implantada e Acesso

O sistema é servido pelo próprio Flask/Waitress: API e build React usam a mesma porta.

| Ambiente | Endereço | Observação |
| --- | --- | --- |
| Produção self-hosted | `http://100.122.174.74:5050` | Samsung Galaxy A71 · Termux + Tailscale. O aparelho e a tailnet precisam estar ativos. |
| Avaliação local | `http://127.0.0.1:5050` | Use quando o servidor estiver rodando na mesma máquina. |
| Banco de demonstração | `professor` / `professor123` | Credenciais do seed fictício; não use no banco real. |

- O ambiente de produção usa o banco real `backend/instance/club_girassol.db`, que não é versionado.
- Para avaliação com dados fictícios, use o seed e um banco separado.
- A disponibilidade do Galaxy A71 depende de o Termux, o Waitress e o Tailscale estarem ativos.

Validação local realizada em 12/12/2026 com o build atual e banco fictício:
`/api/health` OK, login do professor OK, Dashboard com 4 vendas no mês, 24 peças listadas e SPA respondendo HTTP 200.

## Implantação no Servidor (Termux / Linux)

O pacote de atualização deve preservar `backend/instance/`, `backend/.env`, `backups/`
e `storage/`. Nunca copie o banco de produção por cima de um ambiente de demonstração.

```bash
# No servidor, dentro da pasta do projeto
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

# O build do frontend deve estar em frontend/dist
# Para gerar em outro computador: cd frontend && npm ci && npm run build

# .env de produção (nunca versionar)
# FLASK_HOST=0.0.0.0
# FLASK_PORT=5050
# WAITRESS_THREADS=8
# SECRET_KEY=<chave-forte>
# JWT_SECRET_KEY=<chave-forte>

python wsgi.py
```

No Termux, instale as dependências do sistema conforme o ambiente disponível
(`pkg install python nodejs-lts`), mantenha o build em `frontend/dist` e execute
`python wsgi.py` a partir de `backend/`. O `wsgi.py` força `APP_ENV=production` e
recusa iniciar com chaves padrão ou fracas.

### Windows

```powershell
backend\.venv\Scripts\Activate.ps1
python backend\wsgi.py
```

Ou use os scripts de operação em `scripts/windows/`.

### Tailscale

1. Instale o Tailscale no servidor e entre na mesma tailnet do avaliador.
2. Descubra o IP com `tailscale ip -4`.
3. Libere a porta configurada em `FLASK_PORT` (padrão `5050`).
4. Acesse `http://<ip-tailscale>:5050` a partir de um dispositivo autorizado.

## Manutenção

### Rotina de atualização

1. Gere um backup pela tela **Backups** ou pelo CLI.
2. Pare o servidor.
3. Atualize o código e o `frontend/dist` sem tocar em `backend/instance/`.
4. Rode `pytest` e `npm run build` no ambiente de preparação.
5. Reinicie o servidor e valide login, Dashboard, PDV e Relatórios.

### Banco e backups

- Banco de produção: `backend/instance/club_girassol.db`.
- Backups locais: `backups/`; retenção de 3 manuais e 3 automáticos, com segurança preservada.
- Restauração: use a tela **Backups** e confirme com `RESTAURAR`.
- Nunca versione banco, `.env`, fotos de clientes, backups ou credenciais.

### Testes e build

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest

cd ..\frontend
npm run lint
npm run build
```

## Documentação da Entrega

- [Manual do Usuário](Manual_do_Usuario.pdf) — fluxos de uso, módulos e demonstração.
- [Relatório de Utilização de IA](Relatorio_de_Utilizacao_de_IA.pdf) — ferramentas, prompts, decisões e supervisão humana.
- [Plano e Casos de Teste](TestCasePlan.md) — casos, evidências e defeitos corrigidos.
- [Plano de Testes em PDF](atividade/TestCasePlan.pdf).
- [Manual de operação e recuperação](docs/manual_operacao_producao.md).
- [Auditoria da migração legada](docs/auditoria_migracao_legado.md).
