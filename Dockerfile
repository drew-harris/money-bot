FROM docker.io/library/node:22.22.0-bookworm-slim AS node
FROM docker.io/library/rust:1.99.1-slim-bookworm AS tools
COPY --from=node /usr/local/ /usr/local/

WORKDIR /app

# Include Node headers and a compiler for SQLite's native fallback build.
ENV npm_config_nodedir=/usr/local
RUN apt-get update \
  && apt-get install --no-install-recommends -y ca-certificates python3 make g++ fontconfig fonts-liberation \
  && rm -rf /var/lib/apt/lists/* \
  && npm install --global pnpm@10.33.0

COPY package.json pnpm-lock.yaml ./
COPY scripts/build-thermal.sh scripts/
COPY vendor/thermal-src.tar.gz vendor/
RUN pnpm install --frozen-lockfile

COPY thermal.json ./
COPY migrations/ migrations/
COPY src/ src/
RUN pnpm typecheck

FROM tools AS build
RUN pnpm build

FROM docker.io/library/debian:bookworm-slim AS production
RUN apt-get update \
  && apt-get install --no-install-recommends -y ca-certificates libstdc++6 fontconfig fonts-liberation \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /app/dist/money/ /app/
ENV DATABASE_URL=/app/data/money-bot.db
VOLUME ["/app/data"]
ENTRYPOINT ["/app/run"]
