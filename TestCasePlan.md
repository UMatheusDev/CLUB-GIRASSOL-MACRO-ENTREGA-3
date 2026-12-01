# Club Girassol — Plano e Casos de Teste

**Evidências de Testes — Macro Entrega 3**

- **Projeto:** Club Girassol
- **Data:** 01/12/2026
- **Branch:** master
- **Commit de referência:** 29cd1af
- **Resultado da suíte:** 133 passed, 9 skipped, 1 warning
- **Build de produção:** TypeScript + Vite concluído com sucesso

## 1. Escopo e Estratégia de Testes

A estratégia combina testes automatizados de API, validação do build de produção, verificação funcional dos fluxos críticos e revisão de responsividade. O objetivo é reduzir risco nos pontos que afetam o caixa, o repasse das consignantes e a integridade dos dados.

**Tipos de teste aplicados:**

- **Unitários e integração de API com Pytest:** Flask test client, banco SQLite isolado e fixtures por cenário. São 14 arquivos e 142 testes mapeados.
- **Build de produção TypeScript/Vite:** `tsc -b && vite build` executado com sucesso.
- **Validação funcional:** login, consignantes, peças, PDV, venda retroativa, relatórios, PDF de consignação e backups.
- **Responsividade:** tabela desktop em telas largas, cards empilhados no mobile e valores monetários sem quebra.

**Em escopo:** autenticação JWT, CRUD de consignantes, peças e promoções, PDV com split de pagamentos, venda com data retroativa, cálculo de repasse, PDF de consignação e backups.

**Fora do escopo desta execução:** teste de carga, integração real com Google Drive usando credenciais reais, teste em dispositivo físico Android/Termux e migração canônica completa. Os 9 testes de migração foram ignorados por ausência do banco legado canônico local.

**Ambiente:** Python 3.14.4, pytest 9.2.0, Node.js v24.15.0, npm 11.12.1, SQLite temporário por fixture, branch master no commit 29cd1af.

**Critérios de saída:** nenhuma falha nos testes executáveis; build de produção sem erros; regras financeiras e de integridade preservadas; evidências registradas com comandos, resultados e commits correspondentes.

## 2. Casos de Teste Detalhados

| ID | Módulo | Cenário | Pré-condições | Passos | Dados de entrada | Resultado esperado | Critério de validação | Status |
|---|---|---|---|---|---|---|---|---|
| TC-01 | Autenticação | Login de administrador com credenciais válidas | Usuário admin cadastrado; API disponível. | 1. POST /api/auth/login. 2. Ler token JWT. 3. Acessar rota protegida com Bearer. | username=admin; password=senha-segura. | HTTP 200; token_type=Bearer; expira em 8 h; resposta sem password_hash; rota protegida acessível. | test_login_retorna_token_jwt; test_rota_protegida_com_token_valido. | Passou |
| TC-02 | Autenticação | Credenciais inválidas, ausência de token e setup duplicado | Admin já criado; rotas protegidas ativas. | 1. Login com senha errada. 2. Chamar rota sem token e com token inválido. 3. Tentar novo setup. | password=senha-errada; Authorization: Bearer token-invalido; segundo usuário invasor. | HTTP 401 para login/rotas; HTTP 409 no segundo setup; health permanece público. | test_login_rejeita_senha_incorreta; test_rotas_protegidas_sem_token; test_setup_bloqueado_apos_primeiro_administrador. | Passou |
| TC-03 | Consignantes | Cadastro, listagem e pesquisa de consignante | Base limpa; usuário autenticado. | 1. POST /api/consignantes. 2. GET /api/consignantes. 3. Pesquisar por nome/CPF. | Maria Silva; CPF 123.456.789-00; telefone (11) 99999-0000. | HTTP 201; id positivo; created_at preenchido; registro retornado na listagem e busca. | test_cria_consignante; test_lista_e_pesquisa; test_obtem_consignante_e_retorna_404. | Passou |
| TC-04 | Consignantes | CPF duplicado e bloqueio de exclusão com peças (RN-05) | Consignante existente; peça CG-0001 vinculada. | 1. Cadastrar segundo registro com o mesmo CPF. 2. Excluir consignante com peça. | CPF repetido 123.456.789-00; DELETE /api/consignantes/{id}. | HTTP 409 nos dois fluxos; mensagem de CPF duplicado; RN-05 impede exclusão; registro preservado. | test_rejeita_cpf_duplicado; test_rn05_impede_exclusao_com_pecas. | Passou |
| TC-05 | Peças | Cadastro com código automático, padrões e validação de comissões | Consignante cadastrada; usuário autenticado. | 1. POST /api/pecas. 2. Conferir código/status/comissões. 3. Enviar comissões inválidas. | valor_venda=5000; comissão padrão; tentativa 70/40 e apenas comissao_loja=70. | HTTP 201; código CG-0001; status Disponivel; comissão 65/35; foto_path nulo. Comissões inválidas retornam 400. | test_cria_peca_com_codigo_automatico_e_padroes; test_valida_soma_das_comissoes; test_exige_as_duas_comissoes. | Passou |
| TC-06 | Peças | Filtros, busca e visualização rápida da peça | Peças cadastradas com categorias, marcas e status variados. | 1. Buscar por código/descrição/marca. 2. Filtrar status e tipo de comissão. 3. Clicar na miniatura. | search=CG-0001; status=Disponivel; tipo_comissao=fixa/variavel. | Lista filtrada corretamente; modal de preview abre com foto/placeholder, código, status, descrição, consignante, categoria, marca, tamanho, cor, valor, comissão e entrada; fecha por botão, backdrop e ESC. | test_lista_pesquisa_e_filtros; test_lista_filtra_por_tipo_de_comissao; build TypeScript/Vite; validação funcional do modal. | Passou (build + funcional) |
| TC-07 | Peças | Upload e conversão segura de foto | Pillow disponível; storage local configurado. | 1. Enviar JPEG 2000×1000. 2. Conferir arquivo gerado. 3. Enviar imagem falsa. | JPEG 2000×1000; arquivo texto renomeado como imagem. | Arquivo .webp em products/, 1080×540, RGB; imagem pequena não é ampliada; formato inválido retorna 400. | test_upload_de_foto_e_convertida_para_webp; test_rejeita_formato_de_foto_invalido; test_rejeita_imagem_falsa. | Passou |
| TC-08 | Vendas | Venda com múltiplas peças e pagamentos divididos | Duas peças disponíveis; caixa autenticado. | 1. POST /api/vendas com duas peças. 2. Conferir totais, status e pagamentos. | Peças 5000 + 3000; Pix 5000 + Cartão 3000. | HTTP 201; total 8000; loja 5200; consignantes 2800; status Concluida; identificador de 32 caracteres; peças Vendidas. | test_realiza_venda_com_split_e_status; test_split_arredonda_sem_perder_centavos. | Passou |
| TC-09 | Vendas | Registro de venda com data retroativa | Peça disponível; usuário autenticado. | 1. Enviar data_venda retroativa. 2. Conferir created_at. 3. Enviar data inválida e futura. | data_venda=2020-01-15; ISO 2020-01-15T10:30:00; inválida 15/01/2020; futura 2999-01-01. | Venda persistida com a data informada ao meio-dia local; datas inválidas/futuras retornam 400 com mensagem clara; sem data_venda mantém o comportamento atual. | test_venda_aceita_data_retroativa; test_venda_aceita_data_venda_iso; test_rejeita_data_venda_invalida; test_rejeita_data_venda_futura. | Passou |
| TC-10 | Vendas | Regras de consistência RN-06, RN-07 e RN-08 | Peças 8000/5000 disponíveis. | 1. Pagar 7999 por venda de 8000. 2. Pagar 9000. 3. Vender peça já vendida. | Pix 7999/9000; reaproveitamento de peça Vendida. | RN-07 retorna 400; RN-08 retorna 409; RN-06 retorna 409; nenhuma venda parcial é persistida; estoque permanece coerente. | test_soma_de_pagamentos_divergente_aborta_sem_persistir; test_pagamento_individual_maior_que_total; test_peca_indisponivel_aborta_venda. | Passou |
| TC-11 | Relatórios | Cálculo de repasse da consignante e descontos | Quatro peças com comissões fixa/variável; venda Pix. | 1. GET /api/consignantes/{id}/relatorio-consignacao. 2. Conferir resumo e itens. 3. Repetir com descontos. | Peças 5000, 3000, 2000 (50/50), 1000 (40/60); venda Pix 5000; descontos 1000 e 10%. | Disponíveis 2; vendidas 2; total vendido 5000; loja 2950; repasse 2050; acumulado 1050→2050. Com descontos: vendido 6700; descontos 1300; loja 3950; repasse 2750. | test_relatorio_consignacao_calculos_e_acumulado; test_relatorio_consignacao_com_descontos; test_relatorio_pecas_grupos_e_calculos. | Passou |
| TC-12 | PDF de consignação | Geração do PDF com fechamento e repasse da cliente | Relatório de consignação carregado no frontend; build disponível. | 1. Abrir extrato da consignante. 2. Baixar PDF. 3. Conferir tabela, total e mensagem final. | Itens do período; colunas Data, Peça, Valor, Loja, Repasse. | PDF sem coluna Acumulado; linha TOTAL com somas de Valor/Loja/Repasse; repasse a receber pela cliente em destaque; mensagem 'Caro cliente, seu repasse será R$ ...'; marca d'água discreta; valores sem quebra. | npm run build; revisão funcional do fluxo de exportação. Não há teste automatizado de PDF no backend. | Passou (build + revisão) |
| TC-13 | Backups | Criação, listagem e retenção de backups | Banco SQLite válido; pasta de backups isolada. | 1. Criar 4 backups manuais. 2. Listar. 3. Verificar integridade e retenção. | 4 arquivos club_girassol_manual_*.db; backups automáticos e de segurança. | Restam os 3 manuais mais recentes; arquivos não gerenciados não aparecem; segurança não entra na retenção; PRAGMA integrity_check = ok. | test_cria_backup_manual_e_lista; test_retencao_mantem_apenas_tres_backups; test_listagem_ignora_arquivos_nao_gerenciados. | Passou |
| TC-14 | Backups | Restauração segura e rejeição de arquivos inválidos | Banco atual com dados; upload .db disponível. | 1. Enviar backup válido. 2. Conferir backup de segurança. 3. Enviar texto renomeado, extensão inválida e SQLite sem tabelas. | Backup válido; falso.db; arquivo.txt; SQLite com tabela foo. | Restauração 200 com club_girassol_pre_restore_*; dados substituídos e íntegros; inválidos retornam 400; falha de segurança retorna 500 sem trocar o banco. | test_restaura_banco_valido_criando_backup_de_seguranca; test_rejeita_arquivo_de_texto_renomeado; test_aborta_restauracao_se_backup_de_seguranca_falhar. | Passou |
| TC-15 | Frontend / Responsividade | Build de produção e adaptação mobile das listagens | Dependências instaladas; dist gerado. | 1. Executar npm run build. 2. Revisar breakpoints da tabela de Peças. 3. Conferir cards de KPI e preview. | TypeScript + Vite; viewport mobile, tablet e desktop. | Build sem erros; tabela desktop apenas em telas largas; cards empilhados no mobile sem rolagem interna; valores monetários sem quebra; modais acessíveis. | npm run build; validação responsiva e funcional. Sem teste E2E automatizado no repositório. | Passou (build + revisão) |

## 3. Evidências de Execução

### Backend — Pytest

```text
cd backend
.\.venv\Scripts\python.exe -m pytest -q -rs

133 passed, 9 skipped, 1 warning in 28.34s
```

Os 9 skips são exclusivamente de `test_migracao_legado.py`: “Banco legado canônico não está disponível nesta máquina”. O warning é um `SAWarning` de autoflush no teste de rollback de vendas; não representa falha.

### Frontend — Build de produção

```text
cd frontend
npm run build

> tsc -b && vite build
✓ built in 1.10s
```

O build gerou os chunks de Dashboard, Peças, Vendas, Relatórios, Backups, PDF/consignação e o bundle principal. Os testes de produção que dependem de `frontend/dist/index.html` foram executados.

### Distribuição da suíte

| Módulo | Testes | Situação |
|---|---:|---|
| Vendas | 29 | passed |
| Peças | 21 | passed |
| Backups | 15 | passed |
| Google Drive | 11 | passed |
| Consignantes | 10 | passed |
| Autenticação | 9 | passed |
| Promoções de peças | 9 | passed |
| Migração legada | 9 | skipped |
| Relatórios de consignante | 8 | passed |
| Produção | 8 | passed |
| Relatórios gerais | 6 | passed |
| Dashboard | 3 | passed |
| Usuários | 3 | passed |
| Health | 1 | passed |

### Histórico recente do repositório

| Commit | Mensagem |
|---|---|
| 29cd1af | feat: preview de peca e data retroativa na venda |
| 270e48e | fix: responsividade mobile da tabela de pecas |
| 8597d5d | feat: atualiza dashboard, pecas e cards de relatorios e consignantes |
| e2913ac | feat: migra banco legado e organiza backup gerenciados |
| 21eaf29 | fix: gera ids compativeis com http no pdv |
| b6b4d8a | feat: bloqueia credito do club em novas vendas |

## 4. Registro de Defeitos e Correções Aplicadas

| ID | Módulo | Defeito identificado | Correção aplicada | Evidência / status |
|---|---|---|---|---|
| DEF-01 | Peças | Tabela de 6 colunas comprimida no mobile; descrições reduzidas a poucas letras e badges sobrepostos à data/comissão. | Tabela desktop restrita a telas xl; cards verticais empilhados abaixo do breakpoint, com foto, status, descrição completa, consignante, valor, comissão, entrada e ações em rodapé. | Commit 270e48e; build de produção validado. |
| DEF-02 | Vendas | Ausência de campo para lançar vendas retroativas com a data correta. | Campo opcional data_venda (YYYY-MM-DD ou ISO), validação de formato/futuro, persistência ao meio-dia local e input de data no PDV com max=hoje. | Commit 29cd1af; 4 testes dedicados aprovados. |
| DEF-03 | PDF de consignação | Coluna Acumulado redundante, ausência de fechamento TOTAL e repasse da cliente pouco explícito. | Remoção de Acumulado; colunas Data/Peça/Valor/Loja/Repasse; linha TOTAL com somas; 'A receber pela cliente (repasse)'; mensagem final centralizada e marca d'água discreta. | Build TypeScript/Vite aprovado; revisão do fluxo de exportação. |
| DEF-04 | Peças / UX | Não havia visualização rápida da peça a partir da foto. | Miniatura clicável em desktop e mobile; modal responsivo com foto ampliada, fallback, dados completos, status, valor, comissão, entrada e ação Editar peça. | Commit 29cd1af; build aprovado. |
| DEF-05 | Empacotamento | ZIP gerado no Windows com separador \ podia extrair incorretamente no Linux/Termux. | Pacote recriado com Python zipfile e caminhos POSIX (/), excluindo código-fonte desnecessário, caches, ambientes virtuais, backups e banco de produção. | Validação: posix=True; 107 arquivos no pacote final. |
| DEF-06 | Backups | Listagem exibia arquivos arbitrários/pré-migração e a retenção misturava backups manuais e automáticos. | Filtro por prefixos gerenciados; retenção separada para manual/automático; preservação de backups de segurança; arquivos antigos movidos para backups_arquivo. | Commit e2913ac; 15 testes de backup aprovados. |
| DEF-07 | Dashboard / Relatórios | Gráfico de 12 meses pouco acionável; pílulas do topo sem navegação; cards de KPI com valores monetários quebrando linha. | Série diária do mês atual; pílulas clicáveis para Consignantes/Peças/Vendas; card Top consignantes em marrom escuro; valores nowrap/tabular-nums e grids responsivos. | Commits 8597d5d e anteriores; build aprovado. |

## Conclusão

A suíte executável está verde, o build de produção está íntegro e os fluxos críticos possuem cobertura automatizada ou evidência funcional rastreável. As pendências documentadas são de escopo controlado: migração canônica, banco legado ausente e validação visual/E2E de PDF e responsividade em dispositivo físico.
