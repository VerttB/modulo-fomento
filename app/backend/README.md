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

O comando preenche apenas `pesquisadores.imagem` para quem tem Lattes e imagem ausente, incluindo quem já tem nome. Reutiliza fotos já armazenadas; para os demais, acessa diretamente `SIMCC_RESEARCHERS_V2_URL/{lattes}/image`, usando o Lattes cadastrado. Confirma uma resposta HTTP de imagem antes de armazenar a URL; não depende do nome nem de busca intermediária. Não altera nome, status, cidade ou território. A migration copia as URLs da tabela anterior de fotos e a preserva. As respostas da API de pesquisadores passam a incluir `imagem`.

Cada gravação é confirmada antes de avançar o checkpoint, e cada pesquisador gera uma linha de progresso. Em falha, execute o mesmo comando. O caminho e o último UUID são exibidos no início. O checkpoint fica em `INGESTOES_PATH/imagens_pesquisadores_lattes.checkpoint.json` e é mantido inclusive após concluir; use `--reiniciar` para uma nova varredura dos que continuam sem imagem. O novo caminho permite consultar diretamente por Lattes quem já foi percorrido pelos scripts anteriores. `--tamanho-lote` ajusta a leitura do banco, sem limitar a quantidade total processada.

No Docker, mantenha `INGESTOES_PATH=/app/storage/ingestoes` para usar o volume persistente do Compose. Se mudar o caminho ou usar `--checkpoint`, monte esse diretório em volume para preservar a retomada entre containers. Execute uma instância por checkpoint.

O SIMCC pode não fornecer foto pessoal: `image_university` é a marca da instituição e não é usado. Sem foto retornada, o campo continua vazio (`sem_imagem`). Pesquisadores sem nome também podem receber a foto. Respostas 404 e 204 são contabilizadas como `sem_imagem`. Erros HTTP e respostas com conteúdo que não seja imagem interrompem a execução e preservam o cursor para nova tentativa.
