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

The pipeline creates its tables on startup. Run the full daily pipeline with:

```powershell
uv run python main.py
```

Optional arguments set the lookback window in hours and the number of email articles:

```powershell
uv run python main.py 24 10
```