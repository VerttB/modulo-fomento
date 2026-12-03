# API — Módulo de Fomento

Serviço FastAPI versionado sob `/api/v1`. Consulte o README da raiz para instruções do monorepo, configuração, migrações e execução.

## Atualizar nomes de pesquisadores pelo SIMCC

A atualização é um comando operacional, não uma rota HTTP. O comando consulta o SIMCC com `lattes_id` e `collection=all`; atualiza o nome e registra a URL da foto em uma tabela ligada ao pesquisador. Cidade e território continuam sendo preenchidos pelo fluxo das bolsas e pelo CSV de municípios. Execute na raiz do monorepo:

```sh
docker compose run --rm --no-deps api /app/.venv/bin/python -m src.commands.atualizar_pesquisadores_simcc
```

O comando percorre automaticamente os pesquisadores pendentes em lotes de até 100, registra progresso no terminal e salva o ponto de retomada em `INGESTOES_PATH/atualizacao_pesquisadores_simcc.checkpoint.json`. Ao concluir, remove o checkpoint. Se houver falha, execute o mesmo comando para retomar; use `--reiniciar` para ignorar o checkpoint e recomeçar. O tamanho do lote pode ser alterado com `--tamanho-lote 50`.

## Preencher imagens dos pesquisadores cadastrados

Depois de aplicar a migration `0019_pesquisador_imagem`, configure `SIMCC_RESEARCHERS_V2_URL=https://observatoriocti.secti.ba.gov.br/simcc/api/v2/researcher` no `.env` e execute na raiz:

```sh
docker compose run --rm --no-deps api /app/.venv/bin/python -m src.commands.preencher_imagens_pesquisadores
```

Também pode executar em `app/backend/` com as variáveis configuradas: `uv run python -m src.commands.preencher_imagens_pesquisadores`.

O comando monta `SIMCC_RESEARCHERS_V2_URL/{lattes}/image` e grava a URL diretamente, sem consultar ou baixar imagens no SIMCC. Seleciona apenas pesquisadores com Lattes e imagem ausente, preservando URLs existentes, nome, status, cidade e território.

Cada lote é confirmado em uma transação. Em falha, repita o mesmo comando: os registros já preenchidos ficam fora da próxima seleção. Não é necessário checkpoint em arquivo nem `--reiniciar`; checkpoints dos scripts anteriores não são mais utilizados. `--tamanho-lote 500` permite aumentar o lote (padrão 100, máximo 500).

O frontend utiliza o campo `imagem` nas tabelas de pesquisadores, inclusive na página da instituição. Se a URL falhar, mostra as iniciais; sem nome, mostra `?`. Os cartões da Maria usam a foto recebida na resposta ou constroem a rota v2 pelo Lattes, mostrando um ícone em caso de falha. Para essa construção no chat, `VITE_SIMCC_API_URL` deve ser a base `https://observatoriocti.secti.ba.gov.br/simcc/api`.
