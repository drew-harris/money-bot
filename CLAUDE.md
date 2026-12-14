# money-bot

This Discord bot is written in Thermal. Keep application code and tests in `src/*.th`. `pnpm install --frozen-lockfile` builds the pinned Thermal toolchain. Check changes with `pnpm typecheck` and `pnpm test`.

- Keep money values as integer cents.
- Keep external price requests outside synchronous SQLite transactions.
- Register slash commands explicitly with `pnpm deploy:commands`; bot startup must not modify them.
- Use only the Discord gateway intents required by current behavior.
- Run the dev process directly with tuistory; never use a tunnel because this bot does not expose an HTTP port.
