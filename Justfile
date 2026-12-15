default:
    just --list

env environment="dev":
    pass-cli item view "pass://Dev/dashboard-{{environment}}/note" | pass-cli inject --force --out-file backend/.env

dev:
    docker compose -f compose-dev.yaml up -d

dev-down:
    docker compose -f compose-dev.yaml down

# Copy a remote database into the local MongoDB, without the Tactill API keys
[working-directory('backend')]
db-copy: dev
    uv run python -m dev.db_copy

# Reset the fake POS from the local database
[working-directory('backend')]
fake-pos-reset:
    uv run python -m dev.seed_fake_pos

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
