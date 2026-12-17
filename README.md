https://openai.com/news/

https://www.anthropic.com/engineering

https://www.anthropic.com/research

## PostgreSQL

The scraper connects using `DATABASE_URL` or the `POSTGRES_USER`,
`POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, and `POSTGRES_PORT` environment
variables. Put local settings in `.env`; keep that file out of version control.

Copy the template to a local `.env` file and set a strong PostgreSQL password, your
Gemini API key, and Gmail sender credentials:

```powershell
Copy-Item .env.example .env
```

Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey).
The app uses the `gemini-3.8-flash` model. Set `POSTGRES_PASSWORD`,
`GEMINI_API_KEY`, `MY_EMAIL`, and `APP_PASSWORD` in `.env`. Gemini's free tier has
usage limits; check [current pricing](https://ai.google.dev/gemini-api/docs/pricing).
`YOUTUBE_CHANNELS` is an optional comma-separated list of YouTube channel IDs. The
`.env` file is ignored by Git; do not commit it.

Install dependencies and start the local PostgreSQL database:

```powershell
uv sync
docker compose --env-file .env -f docker\docker-compose.yml up -d
```

The pipeline creates its tables on startup. Email is delivered through Gmail by default;
use a 16-character Gmail App Password for `APP_PASSWORD` (not your regular Google password). You can
override `SMTP_HOST` and `SMTP_PORT` for another SSL-enabled SMTP provider. Run the full
daily pipeline with:

```powershell
uv run python main.py
```

Optional arguments set the lookback window in hours and the number of email articles:

```powershell
uv run python main.py 24 10
```

On Gemini's free tier, leave `MAX_DIGESTS_PER_RUN=10` and
`GEMINI_MIN_REQUEST_INTERVAL_SECONDS=13` in `.env`. This uses about 13 requests
per run (10 summaries, two rankings, and the email introduction), spaced below
five requests per minute and below the 20 daily-request limit. It takes about
three minutes to complete.
