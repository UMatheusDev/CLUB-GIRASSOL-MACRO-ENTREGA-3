# Auditoria de migração — sistema legado Club Girassol

**Data:** 2026-11-16
**Escopo:** Fase 13A — auditoria somente leitura, sem migração.
**Legado localizado em:**
- `C:\Users\mr744\OneDrive\Área de Trabalho\club_girassol_v0.6.0` (código/distribuição)
- `C:\Users\mr744\OneDrive\Área de Trabalho\ClubGirassol_Cliente` (instalação do cliente)

> **Regra cumprida:** nenhum arquivo do legado foi modificado, movido ou aberto em modo de escrita.
> Os bancos foram copiados para `backend/instance/audit_legado/bancos/` (ignorado pelo Git) e lidos com `mode=ro`.
> As fotos foram apenas inventariadas em `backend/instance/audit_legado/fotos_manifest.json`.
>
> **Prova de integridade:** os 15 bancos de origem foram comparados por SHA-256 com as cópias —
> **15/15 idênticos byte a byte**. As 9 imagens de cada instalação também permanecem intactas
> (mesma quantidade e tamanho do inventário inicial).

**Script de inspeção:** `backend/scripts/audit_legado.py`
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python scripts\audit_legado.py
```
O script imprime um JSON com inventário, integridade, contagens, fingerprints e todas as anomalias descritas abaixo.

---

## A. Inventário de bancos e backups

Foram encontrados **15 arquivos SQLite** (todos com `PRAGMA integrity_check = ok`):

| Arquivo auditado | Bytes | Modificado | Integridade | clientes | opções | peças | usuários | vendas | grupos |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| `client_database.db` (principal) | 73.728 | 2026-10-03 14:40:06 | ok | 27 | 35 | 186 | 1 | 73 | 72 |
| `client_backup_145912.db` | 73.728 | 2026-10-03 14:40:06 | ok | 27 | 35 | 186 | 1 | 73 | 72 |
| `client_backup_150916.db` | 73.728 | 2026-10-03 14:40:06 | ok | 27 | 35 | 186 | 1 | 73 | 72 |
| `client_backup_214834.db` | 73.728 | 2026-10-03 14:40:06 | ok | 27 | 35 | 186 | 1 | 73 | 72 |
| `dev_database.db` | 73.728 | 2026-10-03 14:27:03 | ok | 27 | 35 | 186 | 1 | 73 | 72 |
| `dev_backup_142703.db` | 73.728 | 2026-10-03 14:27:03 | ok | 27 | 35 | 186 | 1 | 73 | 72 |
| `dev_backup_142707.db` | 49.152 | 2026-10-03 14:24:01 | ok | 2 | 35 | 7 | 1 | 2 | 1 |
| `dev_backup_141832.db` | 32.768 | 2026-10-03 14:17:59 | ok | 2 | — | 7 | 1 | 5 | — |
| `dist_database.db` | 49.152 | 2026-09-27 10:50:01 | ok | 2 | 35 | 7 | 1 | 0 | 0 |
| `dist_backup_2026-09-27_105001909565.db` | 49.152 | 2026-09-27 10:50:01 | ok | 2 | 35 | 7 | 1 | 0 | 0 |
| `dist_backup_2026-09-09_180921049730.db` | 32.768 | 2026-09-07 15:44:15* | ok | 2 | — | 7 | 1 | 5 | — |
| `dist_backup_2026-09-07_032202258501.db` | 32.768 | 2026-09-07 03:19:13 | ok | 2 | — | 0 | 1 | 0 | — |
| `dist_backup_2026-09-07_031555852694.db` | 32.768 | 2026-09-07 02:40:41 | ok | 0 | — | 0 | 1 | 0 | — |
| `dist_backup_2026-09-07_031509809880.db` | 32.768 | 2026-09-07 02:40:41 | ok | 0 | — | 0 | 1 | 0 | — |
| `dist_backup_2026-09-07_025354561032.db` | 32.768 | 2026-09-07 02:20:15 | ok | 2 | — | 7 | 1 | 5 | — |

\* nome do arquivo indica 2026-09-09, mas o mtime do arquivo é 2026-09-07 (cópia de backup).

**Duplicidade lógica:** `client_database` + 3 backups do cliente + `dev_database` + `dev_backup_142703` têm o mesmo fingerprint lógico `5e6e0c5b6586` — conteúdo idêntico, apesar de hashes binários diferentes (layout de páginas/free-list do SQLite difere entre instalações).

**Fonte oficial recomendada:** `ClubGirassol_Cliente\database\club_girassol.db`, copiado como `client_database.db`.
- É o arquivo com mtime mais recente (2026-10-03 14:40:06).
- Possui exatamente o mesmo conteúdo do banco de desenvolvimento mais novo.
- Seus 3 backups são consistentes com ele.
- Os demais bancos são versões parciais/antigas (7 peças, 0 vendas etc.) e não devem ser usados como fonte.

**Não auditado:** `club_girassol_v0.6.0\ClubGirassol_Cliente.rar` (53 MB) — arquivo compactado do cliente; não foi extraído para não ampliar a cópia sem necessidade. O conteúdo extraído equivalente foi analisado.

---

## B. Mapeamento de schema (legado → novo)

### `clientes` → `Consignante`

| Legado | Novo | Transformação |
|---|---|---|
| `id` | `id` | preservar para rastreabilidade (opcional) |
| `nome` | `nome` | `TRIM`; obrigatório (já é NOT NULL) |
| `cpf` | `cpf` | normalizar; **17 vazios impedem migração direta** (novo é NOT NULL/UNIQUE) |
| `telefone` | `telefone` | opcional |
| `email` | `email` | opcional |
| `endereco` | `endereco` | opcional |
| `data_cadastro` | `created_at` | data `YYYY-MM-DD`; decidir hora/fuso |

### `pecas` → `Peca`

| Legado | Novo | Transformação |
|---|---|---|
| `codigo` | `codigo` | preservar `CG-####`; conferir colisão com o banco novo |
| `cliente_id` | `consignante_id` | válido em 100% das peças |
| `foto` | `foto_path` | hoje é só o nome do arquivo; novo espera caminho relativo (`products/...`) |
| `descricao`, `categoria`, `marca`, `tamanho`, `cor` | mesmas colunas | copiar |
| `valor` (REAL) | `valor_venda` (Integer) | `Decimal(str(valor)) * 100` → centavos |
| `data_entrada` | `created_at` | data-only; decidir hora/fuso |
| `status` | `status` | `Disponivel`/`Vendida` já batem com o enum; `Cancelada` não existe no legado |
| `tipo_comissao` + `percentual_loja` + `percentual_cliente` | `comissao_loja` + `comissao_consignante` | `fixa`/NULL → 65/35; `variavel` → percentuais informados |

### `vendas_grupos` → `Venda`

| Legado | Novo | Transformação |
|---|---|---|
| `grupo_id` | `identificador_grupo` | 5 grupos com 2 caracteres, 55 com 3 e 12 UUIDs de 32; todos cabem em String(32) |
| `data_venda` | `created_at` | data-only; decidir hora/fuso |
| `forma_pagamento` | `Pagamento` (1:N) | string `Forma:valor`; 44 grupos sem informação |
| — | `valor_total` | `SUM(vendas.valor_venda)` por grupo |
| — | `comissao_loja_total` | `SUM(vendas.valor_loja)` |
| — | `valor_consignantes_total` | `SUM(vendas.valor_cliente)` |
| — | `status_venda` | todas as vendas legadas são concluídas → `Concluida` |

### `vendas` → `VendaItem`

| Legado | Novo | Transformação |
|---|---|---|
| `peca_id` | `peca_id` | 3 linhas apontam para peças inexistentes |
| `valor_venda` | `valor_vendido` | centavos |
| `percentual_loja`, `percentual_cliente` | `comissao_loja`, `comissao_consignante` | quando NULL usar 65/35 (comportamento efetivo confirmado) |
| `valor_loja`, `valor_cliente` | — | não existem no novo item; servem para conferir o split |
| `grupo_id` | `venda_id` | agrupar por `vendas_grupos` |

### `usuarios` → `User`

| Legado | Novo | Transformação |
|---|---|---|
| `usuario` | `username` | usuário `admin` |
| `senha` | `password_hash` | hash `scrypt` no formato do Werkzeug — compatível, pode ser preservado |
| — | `created_at` | sem data no legado; usar a data da migração |

### `opcoes_peca`

35 registros (20 categorias + 15 tamanhos) usados como domínio no legado. O novo schema não possui tabela equivalente — categorias/tamanhos são texto livre em `Peca`. Recomendação: não migrar a tabela; usar os valores como referência de normalização.

---

## C. Anomalias e conflitos com o novo schema

### C.1 Consignantes — CPF

- **27 consignantes**, **0 CPF nulo**, **17 CPF vazios**, **10 CPF preenchidos**.
- Os 10 preenchidos estão no formato `000.000.000-00` e passam na validação dos dígitos verificadores.
- **0 CPFs duplicados**.
- **17 registros sem CPF** (o novo schema exige `NOT NULL` + `UNIQUE`):

| ID | Nome |
|---:|---|
| 5 | Karoline Sousa |
| 9 | Ana Gabryele |
| 11 | Raíssa Costa |
| 13 | Clara Marques |
| 14 | Vineide França |
| 15 | Loyane Vidal de Negreiros Reis |
| 19 | Karine Tavares |
| 23 | Suânia Barbosa |
| 24 | Shirley Farias |
| 25 | Glauciane Israely Leal Lima |
| 26 | Renata Paiva |
| 27 | Rafaelle Xavier |
| 28 | Raquel Figueiredo |
| 29 | Leonarda Barros |
| 30 | Laura |
| 31 | Karol Melo |
| 32 | Jamilles |

- **3 consignantes sem nenhuma peça:** IDs 5 (Karoline Sousa), 8 (Vanusa Ribeiro Albuquerque) e 30 (Laura).

### C.2 Peças

- **186 peças**, **117 `Disponivel`**, **69 `Vendida`**, **0 status inesperado**.
- **0 códigos fora do padrão** `CG-####`, **0 códigos duplicados**.
- Sequência: **CG-0001 a CG-0191**, com **5 lacunas**: `CG-0041`, `CG-0042`, `CG-0043`, `CG-0044` e `CG-0076` (peças excluídas no legado).
- **0 peças sem consignante válido**, **0 valores nulos/negativos/zero**, **0 valores com mais de 2 casas decimais**.
- Valor total em estoque: **R$ 5.209,00** (117 peças disponíveis); vendido: **R$ 2.662,00** (69 peças).

### C.3 Vendas órfãs, duplicadas e divergência de estoque

**72 grupos** de venda e **73 linhas** de venda (uma linha = uma peça).

**Vendas órfãs (peça inexistente) — 3 registros:**

| Venda ID | Peça ID | Grupo | Data | Valor |
|---:|---:|---|---|---:|
| 25 | 86 | `g25` | 2026-07-28 | R$ 32,00 |
| 41 | 86 | `g41` | 2026-07-28 | R$ 32,00 |
| 52 | 119 | `g52` | 2026-09-09 | R$ 180,00 |

**Peça vendida duas vezes — 1 caso:** peça **75 / CG-0067** (“Vestido laranja estampa flores decote V”, R$ 42,00) aparece nas vendas 10 (`g10`, 24/07) e 22 (`g22`, 31/07), com o mesmo valor.

**Reconciliação de valores:**
- Soma das 73 linhas de venda: **R$ 2.948,00**
- Valor das 69 peças marcadas como vendidas: **R$ 2.662,00**
- Diferença: **R$ 286,00** = R$ 244,00 (3 vendas órfãs: 32 + 32 + 180) + R$ 42,00 (venda duplicada da peça 75).

**Estoque × vendas:**
- 69 peças `Vendida` e **70 linhas de venda válidas** (73 − 3 órfãs).
- Exatamente **69 peças distintas** entre as linhas válidas → a diferença de 1 é a duplicidade da peça 75.
- **0 peças vendidas sem linha de venda** e **0 peças disponíveis com linha de venda**.

### C.4 Valores monetários (REAL → centavos)

- **0 valores** com mais de 2 casas decimais reais (peças e vendas).
- **6 linhas** apresentam artefato de representação binária ao multiplicar por 100 (ex.: 37,05 → 3704.999999…): vendas 13, 27, 29, 31, 45 e 60. Conversão segura: `Decimal(str(valor)).quantize(0.01) * 100`.
- **73/73** linhas fecham `valor_loja + valor_cliente == valor_venda` na comparação decimal com 2 casas.
- **0** divergências entre `vendas.valor_venda` e `pecas.valor`.
- Totais: faturamento **R$ 2.948,00**, loja **R$ 1.861,30**, consignantes **R$ 1.086,70**.

### C.5 Pagamentos

- **44 de 72 grupos não têm nenhuma informação de pagamento** (NULL).
- **28 grupos** têm string no formato `Forma:valor`:
  - **Pix: 26 grupos**
  - **Cartão de Crédito: 2 grupos**
  - Nenhum registro de Dinheiro ou Crédito Club.
- Nas **73 linhas de venda**, 57 têm pagamento NULL; 16 têm o mesmo texto do grupo.
- **12 grupos** têm pagamento no grupo mas as linhas de venda estão NULL — é apenas desnormalização, não conflito.
- **0 grupos** com pagamento nulo no grupo e preenchido na linha.
- **0 divergências** entre o valor embutido na string e a soma das peças do grupo (28/28 conferem).
- O legado **não possui pagamento dividido**: há uma única string por grupo. Não existe tabela de pagamentos, e não há registro de múltiplas formas no mesmo grupo.
- Formatos distintos para parser: `Pix`, `Cartão de Crédito` e `NULL`.

### C.6 Fotografias

- **5 peças** possuem referência de foto: IDs 42–46, códigos **CG-0036 a CG-0040** (2 vendidas, 3 disponíveis).
- **5/5 referências estão quebradas**: os arquivos não existem em nenhuma das duas instalações (nem em `uploads`, nem em `static`, nem em `dist`).
- **9 imagens físicas** em `uploads/pecas/` (20.194.806 bytes ≈ 19,26 MB) e **0 delas é referenciada** pelo banco → **9 fotos órfãs**.
- Os caminhos do banco guardam apenas o nome (`<uuid>.png`), enquanto os arquivos físicos estão em `uploads/pecas/<uuid>.png`; além do prefixo, **nenhum dos 5 nomes coincide** com os 9 arquivos existentes.

Fotos órfãs:
`2ccfef5acc8747d1998f10c522041238.png`, `42386476d38d49bd81f301efd20b9737.png`,
`4b7bbf6bee71449d9d959061165c9e0b.png`, `506a5111f8b64f43bc09096f69a9d9bc.png`,
`7087dcbe68d547d9af6823c000c5a3c6.png`, `91afb8aea5674917b6b0106097bef311.png`,
`9eecf9f0d7674b07a2131fe2ff5808c0.png`, `ac046986610d4573875611f302adb769.png`,
`e14a26bfbcb742989efd50a918158d5c.png`.

### C.7 Datas

- Todas as datas têm exatamente **10 caracteres**, formato **`YYYY-MM-DD`**.
- Intervalos: clientes 2026-07-12 a 2026-09-28; peças 2026-07-13 a 2026-09-29; vendas 2026-07-06 a 2026-09-29.
- **0 datas vazias, inválidas ou futuras**.
- O legado **não registra hora nem timezone**; o novo schema usa `DateTime(timezone=True)`.

### C.8 Comissões

- Peças:
  - **168 `fixa`** com percentuais NULL → o comportamento efetivo nas vendas é **65/35**;
  - **17 `variavel` 50/50**;
  - **1 `variavel` 40/60**: peça **169 / CG-0157** (“Vestido de noiva com detalhes bordados”), atualmente **Disponível**.
- Vendas:
  - **64 linhas** com split efetivo **65/35** (44 com percentual declarado NULL e 20 com 65/35 explícito);
  - **9 linhas** com **50/50** explícito;
  - **0** vendas com percentuais que não somam 100;
  - **0** divergências entre o percentual declarado e o split efetivo dos valores.
- Não foi encontrada comissão diferente de 65/35, 50/50 ou 40/60; **não há 40/60 vendida** no legado.

### C.9 Usuário

- 1 usuário: `admin`, hash **scrypt** no formato do Werkzeug (compatível com o novo `User.password_hash`).

### C.10 Situação do banco novo (destino)

O `backend/instance/club_girassol.db` atual **não está vazio** (dados de teste do desenvolvimento):

| Tabela | Registros |
|---|---:|
| users | 1 |
| consignantes | 2 |
| pecas | 1 (CG-0001) |
| vendas | 1 |
| venda_itens | 1 |
| pagamentos | 1 |

Isso cria conflito direto com a migração (código `CG-0001`, usuário `admin`, consignantes). O destino precisa ser definido antes da importação.

---

## D. Recomendações técnicas (não aplicadas)

1. **Fonte canônica:** usar a cópia de `ClubGirassol_Cliente\database\club_girassol.db` (`client_database.db`), com fingerprint idêntico ao banco de desenvolvimento mais novo e mtime mais recente. Ignorar backups parciais.
2. **Preparar destino:** criar um backup do banco novo e decidir entre **reset limpo** ou migração em banco separado com posterior troca atômica. Não misturar os dados de teste atuais.
3. **Migração transacional:** uma única transação/`commit`, com relatório de contagens antes/depois e rollback em qualquer divergência.
4. **Preservar IDs** de clientes, peças, vendas e grupos para rastreabilidade, criando mapa de IDs; validar sequências (`sqlite_sequence`) e ajustar `CG-####` a partir de **CG-0192** se os códigos forem preservados.
5. **Valores em centavos:** converter com `Decimal`/`ROUND_HALF_UP`, não com float; validar `loja + consignante == total` por item e por grupo.
6. **Pagamentos:** parser `Forma:valor` (split no último `:`), aceitando apenas `Pix` e `Cartão de Crédito`; grupos sem pagamento precisam de decisão (ver aprovações).
7. **Fotos:** não migrar referências quebradas; copiar para `storage/products` apenas arquivos existentes e mapeados; as 9 órfãs precisam de reconciliação manual.
8. **Comissões:** `fixa`/NULL → 65/35; `variavel` → valores armazenados; manter 40/60 da peça CG-0157.
9. **Datas:** definir horário e fuso de conversão (recomendação: 12:00 no fuso da loja, UTC-3, para evitar deslocamento de dia).
10. **Usuário:** preservar hash scrypt do `admin` ou forçar redefinição de senha; decidir política.

---

## E. Decisões de negócio que precisam de aprovação antes da Fase 13B

1. **CPF das 17 consignantes sem documento:** (a) bloquear a migração dessas consignantes, (b) migrar com CPF provisório único (ex.: `SEM-CPF-0005`, 13 caracteres) marcado para revisão, ou (c) unificar em uma consignante “Não identificada”. **Recomendação:** (b) com relatório de pendências.
2. **5 fotos ausentes:** migrar as peças sem foto (foto_path NULL) ou bloquear essas 5 peças até recuperar os arquivos? **Recomendação:** migrar sem foto e registrar pendência.
3. **9 fotos órfãs:** tentar vínculo manual antes da migração ou apenas copiá-las para uma pasta de recuperação sem associá-las? **Recomendação:** copiar para quarentena e não associar automaticamente.
4. **3 vendas órfãs (IDs 25, 41 e 52):** descartar, manter em tabela de auditoria/quarentena, ou recriar peças históricas fictícias? **Recomendação:** quarentena, sem criar peças fictícias.
5. **Venda duplicada da peça 75 (vendas 10 e 22):** manter a primeira (`g10`), a última (`g22`) ou ambas com sinalização? **Recomendação:** manter a primeira e registrar a segunda como anomalia; validar com a loja.
6. **44 grupos sem forma de pagamento:** migrar a venda sem `Pagamento` (totais preservados), criar um registro “Não informado” (exige novo valor no enum) ou bloquear? **Recomendação:** migrar sem pagamento e marcar relatório; não alterar o enum agora.
7. **Pagamentos divididos:** confirmar que o legado só teve uma forma por venda; não há dados para reconstruir múltiplos pagamentos.
8. **Datas sem hora/fuso:** aprovar conversão para 12:00 em `America/Sao_Paulo` (UTC-3) ou 00:00 UTC.
9. **Destino com dados de teste:** autorizar limpeza total do banco novo (após backup) ou migração para banco separado com troca atômica. **Recomendação:** banco separado + troca, preservando o atual como backup.
10. **Códigos e IDs:** preservar `CG-####` (com lacunas) e continuar em `CG-0192`, ou renumerar tudo sequencialmente? **Recomendação:** preservar e ajustar a sequência.
11. **Usuário administrador:** preservar o hash scrypt existente ou obrigar troca de senha no primeiro acesso?
12. **Tabela `opcoes_peca`:** confirmar que não será migrada (categorias/tamanhos permanecem texto livre), usando-a apenas como referência.
