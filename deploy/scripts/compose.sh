#!/usr/bin/env bash
set -euo pipefail
root=$1
release=$2
project=$3
shift 3
export RELEASE_DIR="$release"
RELEASE_SHA=$(cat "$release/.release-sha")
export RELEASE_SHA
exec docker compose --project-directory "$release" --env-file "$root/.env" \
  -p "$project" -f "$release/deploy/compose.yml" "$@"
