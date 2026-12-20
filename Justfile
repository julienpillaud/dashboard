set dotenv-path := "backend/.env"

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

backup:
    docker exec mongodb mongodump --uri "mongodb+srv://$MONGO_USER:$MONGO_PASSWORD@$MONGO_HOST" --db "$MONGO_DATABASE" --archive --gzip > ~/Developer/dashboard-$(date +%F).archive.gz

# Bring the database up to date: local by default, --prod for production, --dry-run to list
[working-directory('backend')]
migrate *options="":
    uv run python -m migrations {{ options }}

# Create one case of each POS anomaly in the local data (after db-local)
[working-directory('backend')]
anomalies:
    uv run python -m dev.anomalies

preprod:
    docker compose -f compose-preprod.yaml up -d --build

lint: lint-back lint-front

[working-directory('backend')]
lint-back:
    uv run ruff check --fix || true
    uv run ruff format
    uv run ty check

[working-directory('frontend')]
lint-front:
    bun run lint
    bun run format
    bun run type-check

tests: tests-back tests-front

[working-directory('backend')]
tests-back *options="":
    uv run pytest {{ options }}

[working-directory('frontend')]
tests-front *options="":
    bun run test {{ options }}

[working-directory('frontend')]
build-front:
    bun run build
    rm -rf ../backend/dist
    cp -r dist ../backend/dist

[working-directory('backend')]
deploy: build-front
    uv run fastapi deploy
