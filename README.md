# Club Girassol

Sistema de gestão para brechó com consignação de roupas e acessórios.

> **Estado atual:** fundação técnica (frontend + backend + banco preparado). Nenhum módulo
> comercial, autenticação ou modelo de dados definitivo foi implementado nesta etapa.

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
├── .gitignore
└── README.md
```

## Requisitos

- Python 3.11+ (testado com 3.14.4)
- Node.js 20+ (testado com 24.15.0)
- npm 10+ (testado com 11.12.1)

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env   # ajuste SECRET_KEY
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

## Frontend

```powershell
cd frontend
npm install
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
- Nenhum dado é migrado nesta etapa.
- Nenhuma tabela definitiva é criada antes da aprovação da modelagem.
- Sem segredos no código: credenciais apenas via `.env`.
