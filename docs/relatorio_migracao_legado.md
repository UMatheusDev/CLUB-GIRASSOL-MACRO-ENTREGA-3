# Relatório de migração — legado → Club Girassol

**Fonte:** `club_girassol.db`
**SHA-256 de origem (sem alteração):** `1fc6d5fac6d178843c815d3309db1202a14845a2483a6232df5947a4c4e53d90`
**Revisão Alembic aplicada:** `9f3c2a7b1d4e`

## Reconciliação

| Item | Resultado |
|---|---:|
| Consignantes | 27 |
| CPFs provisórios | 17 |
| Peças | 186 |
| Peças disponíveis | 117 |
| Peças vendidas | 69 |
| Valor total das peças | R$ 7871.00 |
| Valor disponível | R$ 5209.00 |
| Valor vendido | R$ 2662.00 |
| Vendas migradas | 68 |
| Itens vendidos | 69 |
| Soma dos itens | R$ 2662.00 |
| Pagamentos | 68 |
| Pagamentos “Nao Informado” | 41 |
| Soma dos pagamentos | R$ 2662.00 |
| Quarentena (vendas) | 4 |
| Quarentena (valor) | R$ 286.00 |

## Integridade

- `PRAGMA integrity_check`: **ok**
- `PRAGMA foreign_key_check`: **0 violações**
- Vendas com pagamento divergente: **0**
- Vendas com split divergente: **0**
- Vendas com itens divergentes: **0**

## Regras aplicadas

- 17 CPFs provisórios `SEM-CPF-XXXX` (detalhes apenas em `instance/quarentena_legado/relatorio_sensivel_migracao.json`).
- 5 fotos ausentes migradas com `foto_path = NULL`.
- 0 fotos órfãs copiadas para quarentena (20194806 bytes), sem entrar em `storage/products`.
- 3 vendas órfãs + venda duplicada da peça 75 (4 registros, R$ 286,00) em quarentena, fora do banco.
- 41 grupos sem pagamento migrados com a forma histórica `Nao Informado`; 3 grupos sem pagamento estavam integralmente em quarentena.
- Conferência: os 44 grupos legados sem pagamento = 41 migrados (`Nao Informado`) + 3 grupos em quarentena (g22, g25 e g41).
- Datas convertidas para 12:00 UTC-3 = 15:00 UTC.
- Valores convertidos com `Decimal(ROUND_HALF_UP)` para centavos inteiros.
- Usuário `admin` e hash scrypt preservados; `opcoes_peca` não migrada.

## Quarentena

Os registros completos estão em `registros_quarentena.json` e `.csv`; nenhum nome ou CPF real é gravado neste relatório.

| Venda legado | Peça | Código | Grupo | Data | Valor | Motivo |
|---:|---:|---|---|---|---:|---|
| 22 | 75 | CG-0067 | g22 | 2026-07-31 | R$ 42.00 | venda_duplicada_peca_75 |
| 25 | 86 | — | g25 | 2026-07-28 | R$ 32.00 | peca_inexistente |
| 41 | 86 | — | g41 | 2026-07-28 | R$ 32.00 | peca_inexistente |
| 52 | 119 | — | g52 | 2026-09-09 | R$ 180.00 | peca_inexistente |
