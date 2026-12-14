# money-bot

A Discord paper-trading bot written in Thermal. Prices come from Yahoo Finance;
cash and shares are simulated. SQLite stores accounts, trades and transfers.

**[Browse the source with Thermal highlighting](https://drew-harris.github.io/money-bot/)**
— follow a relative import to open it or click a line number to link to it.

## Discord experience

- `/portfolio [user]` opens an interactive public portfolio with position,
  activity, order, refresh, and liquidation controls.
- `/stock <symbol>` opens a live quote with ticker autocomplete, generated
  charts, selectable time ranges, and Buy/Sell actions.
- `/trade buy|sell` is a quick path to a private order review. Orders require
  confirmation and completed fills receive a public receipt.
- `/leaderboard` opens the paginated global rankings.
- The user context-menu actions `View portfolio` and `Send cash` provide quick
  access without typing a user option.
- An exact, case-insensitive `man` message still immediately buys one share of
  MAN. This intentional shortcut is the reason the bot requires message-content
  access in addition to the Guilds intent.

New traders explicitly create a global `Main` profile from `/portfolio` and
start with $10,000 in simulated cash. Storage is profile-scoped so multiple
portfolios and strategy profiles can be added without rekeying trading data.

## Production setup

Use Linux x86-64. The container builds the pinned Thermal toolchain from this
repository. No separate Thermal checkout, host Node installation, HTTP server
or tunnel is required.

1. In the [Discord Developer Portal](https://discord.com/developers/applications),
   select the production application. Enable **Bot → Message Content Intent**
   for `man`. Install the app with `bot` and `applications.commands` and grant
   View Channel, Send Messages, Attach Files and Embed Links where it will run.
2. From the repository root, run `install -m 600 .env.example .env` **only
   if you don't already have `.env`**. Set `DISCORD_BOT_TOKEN` to the raw bot
   token. The deployer discovers the application ID from the token. No client
   secret is needed. Keep `.env` private.
3. If replacing the original bot, follow the data cutover below **before
   starting the new bot**. Start only one gateway for the production token.

### Keep existing portfolios

Stop the old bot on its host. Back up its entire `data/` directory, including
any SQLite `-wal` and `-shm` files, while stopped. With the original default
path you can run this from the old checkout:

```sh
cp -a data "$HOME/money-bot-backup-$(date +%Y%m%d-%H%M%S)"
```

Reuse that `data/` directory or copy it into the new checkout. Confirm
`data/money-bot.db` is the existing ledger. If the old bot used a custom
`DATABASE_URL`, use that database and its sidecars instead. Containers mount
`./data` at `/app/data` and expect the name `money-bot.db`. The directory
must be writable. An absent file creates a **new empty ledger**.

Startup applies pending SQL migrations using the original Drizzle journal.
Existing traders keep their balances. Reopen commands for fresh controls;
buttons on messages from the TypeScript bot are retired.

### Docker Compose

```sh
docker compose build tools money-bot
docker compose run --rm tools deploy:commands --dry-run
```

Check the application name, ID and global changes in the preview. If needed,
publish the commands, then start the bot:

```sh
docker compose run --rm tools deploy:commands
docker compose up -d money-bot
docker compose logs --tail 50 money-bot
```

Compose loads `.env`. To use the existing encrypted `prod` profile instead,
run the token-dependent commands through `fnox exec -P prod --`, for example
`fnox exec -P prod -- docker compose run --rm tools deploy:commands --dry-run`.
Set `FNOX_AGE_KEY_FILE` to your decryption key path if required.

### Podman

```sh
podman build --layers --target tools -t localhost/money-bot:tools .
podman build --layers -t localhost/money-bot:production .
podman run --rm --env-file .env localhost/money-bot:tools pnpm deploy:commands --dry-run
```

After checking the preview, publish if needed and run with persistent storage:

```sh
podman run --rm --env-file .env localhost/money-bot:tools pnpm deploy:commands
mkdir -p data
podman run -d --name money-bot --restart unless-stopped --env-file .env \
  -v "$PWD/data:/app/data:Z" localhost/money-bot:production
podman logs --tail 50 money-bot
```

Check for `Database ready: /app/data/money-bot.db` and `Money ready as …`.
Verify a known portfolio and `/stock AAPL`. A new trader chooses **Start
trading** in `/portfolio`. Startup never publishes commands. Re-run deployment
after changing Discord registrations; unrelated commands are preserved.

## Local development

Use Node 22.22.0, pnpm 10.33.0, Rust/Cargo 1.99.1 (see `mise.toml`), GNU tar,
gzip and a C compiler. Install Python 3, Make and a C++ compiler if SQLite
needs to build locally. Install fonts and fontconfig for chart labels.

```sh
pnpm install --frozen-lockfile
pnpm typecheck
pnpm test
pnpm commands
pnpm simulate /stock symbol:AAPL
```

Tests and `pnpm simulate` need no credentials. They set `MONEY_DEMO=1` for
offline prices and disposable in-memory storage, even with `DATABASE_URL` set.
Leave `MONEY_DEMO` unset for production. The bot imports `better-sqlite3`,
`drizzle-orm/migrator` and `sharp` directly from Thermal.

Native commands read the process environment. In a POSIX shell, load your
own trusted `.env` with `set -a; . ./.env; set +a`, or use `fnox exec -P prod --`
before each command. `DATABASE_URL` accepts a path or absolute `file:` URL
and defaults to `data/money-bot.db` relative to the working directory.

```sh
pnpm deploy:commands --dry-run
pnpm deploy:commands             # explicit global publication
pnpm start                       # foreground; pnpm dev watches for changes
```

For a packaged release, `pnpm build` creates `dist/money/` with Node, native
dependencies and migrations. Use a fresh `--out-dir` on subsequent builds.
Copy the whole release directory. With `.env` in the working directory you
can run it in tmux without installing Node or pnpm on the target:

```sh
tmux -L money-bot new-session -d -s money-bot -c "$PWD" \
  './dist/money/node --env-file=.env ./dist/money/app/supervisor.cjs'
tmux -L money-bot attach -t money-bot
```

Detach with Ctrl-b then d; stop with Ctrl-C while attached. With a token
already in the environment, the foreground entry point is `./dist/money/run`.

## Thermal toolchain and Helix

`src/main.th` wires up the bot. All application and test code is in `src/*.th`.
`vendor/thermal-src.tar.gz` holds the unpublished compiler, LSP, runtime,
npm bridge and editor grammar sources, including `Cargo.lock`. The install
script builds them in `.thermal/` using the root pnpm lockfile. To refresh
the snapshot, run `sh scripts/vendor-thermal.sh /path/to/thermal`, sync any
changed npm versions, then reinstall and test.

For Helix on Linux, install the Tree-sitter CLI (tested with 0.25.10), run
`sh .thermal/editors/tree-sitter-thermal/install-helix.sh`, and add the
following once to `~/.config/helix/languages.toml`:

```toml
[language-server.thermal]
command = "thermal"
args = ["lsp"]

[[language]]
name = "thermal"
scope = "source.thermal"
file-types = ["th"]
roots = ["thermal.json"]
comment-token = "//"
indent = { tab-width = 4, unit = "    " }
language-servers = ["thermal"]
```

Launch `pnpm exec hx src/main.th` so Helix finds the repository's `thermal`
executable. Use `gd` for definitions, `Space k` for hover and `:format` to
format the current file.

## Source explorer

The static site uses the Thermal Tree-sitter grammar and Helix highlights
from `vendor/thermal-src.tar.gz`. With Python 3.12+, Node 22, a C compiler
and `tree-sitter` 0.25.10 on `PATH`, run `python3 site/build.py` and open
`dist/site/index.html`. The builder checks the highlighted lines against the
originals. It publishes tracked application sources, tests, migrations, the
README and project manifests only.

Choose **Settings → Pages → Build and deployment → Source → GitHub Actions**
once. `.github/workflows/pages.yml` checks pull requests and deploys `dist/site`
on pushes to `main`. To redeploy, run **Actions → Source explorer → Run workflow**
on `main`.
