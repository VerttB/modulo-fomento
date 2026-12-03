#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
root=$1
sha=$2
project=$3
[[ "$root" =~ ^/[a-zA-Z0-9_./-]+$ && "$root" != / && "$root" != *..* ]]
[[ "$sha" =~ ^[a-f0-9]{40}$ && "$project" =~ ^[a-z0-9][a-z0-9_-]*$ ]]
[[ -f "$root/.env" ]]
mkdir -p "$root/releases"
exec 9>"$root/.deploy.lock"
flock -n 9 || { echo 'Outro deploy está ativo.' >&2; exit 1; }
release=$(mktemp -d "$root/releases/$sha.XXXXXX")
tar -xzf "$root/.incoming/$sha.tar.gz" -C "$release"
printf '%s\n' "$sha" > "$release/.release-sha"
previous=$(readlink -f "$root/current" 2>/dev/null || true)
compose() { bash "$release/deploy/scripts/compose.sh" "$root" "$release" "$project" "$@"; }
compose config --quiet
[[ -n "$(compose ps --status running -q db)" ]] || {
  echo 'O PostgreSQL existente não está ativo neste projeto Compose. Deploy bloqueado.' >&2
  exit 1
}
# Não cria volumes nem reinicia o PostgreSQL durante o deploy.
compose build api web
docker pull apache/hop:2.18.0
echo "Versão preparada em $release"
if ! compose run --rm --no-deps api /app/.venv/bin/python -m src.commands.verificar_migrations; then
  echo 'Schema incompatível. Os serviços atuais foram preservados.' >&2
  echo "Após revisar e aplicar manualmente a migration, execute novamente o workflow. Release: $release" >&2
  exit 1
fi
rollback() {
  code=$?
  trap - ERR
  if [[ -n "$previous" && "$previous" == "$root/releases/"* && -f "$previous/.release-sha" ]]; then
    echo "Falha no deploy; restaurando $previous" >&2
    bash "$previous/deploy/scripts/compose.sh" "$root" "$previous" "$project" \
      up -d --no-deps --wait --wait-timeout 120 api web hop-dispatcher || true
  else
    echo 'Sem release anterior gerenciada para rollback automático. Confira os containers.' >&2
  fi
  exit "$code"
}
trap rollback ERR
compose up -d --no-deps --wait --wait-timeout 120 api web hop-dispatcher
compose exec -T web wget -q -O /dev/null http://127.0.0.1:8080/fomento/
compose exec -T api /app/.venv/bin/python -c \
  "from src.core.database import engine; from sqlalchemy import text; c = engine.connect(); c.execute(text('SELECT 1')); c.close()"
ln -s "$release" "$root/.current-$sha"
mv -Tf "$root/.current-$sha" "$root/current"
trap - ERR
echo "Deploy concluído: $sha"
