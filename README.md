# Club Girassol

Sistema de gestão para brechó com consignação de roupas e acessórios.

> **Estado atual:** sistema funcional com autenticação, consignantes, peças, PDV,
> relatórios/PDF, backups e ambiente de demonstração com dados fictícios.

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
│   │   ├── models/         # modelos SQLAlchemy (vazio por enquanto)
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
