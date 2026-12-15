default:
    just --list

env environment="dev":
    pass-cli item view "pass://Dev/dashboard-{{environment}}/note" | pass-cli inject --force --out-file backend/.env

dev:
    docker compose -f compose-dev.yaml up -d

dev-down:
    docker compose -f compose-dev.yaml down

# Prepare the local databases: copy of the remote one (without Tactill API keys) and fake POS
[working-directory('backend')]
db-local: dev
    uv run python -m dev.db_local

# Create one case of each POS anomaly in the local data (after db-local)
[working-directory('backend')]
anomalies:
    uv run python -m dev.anomalies

preprod:
    docker compose -f compose-preprod.yaml up -d --build

[working-directory('backend')]
lint:
    uv run ruff check --fix || true
    uv run ruff format
    uv run ty check

[working-directory('backend')]
tests *options="":
    uv run pytest {{ options }}

[working-directory('frontend')]
build-front:
    bun run build
    rm -rf ../backend/dist
    cp -r dist ../backend/dist

[working-directory('backend')]
deploy: build-front
    uv run fastapi deploy
