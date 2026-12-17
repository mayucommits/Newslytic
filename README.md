# Newslytic

Newslytic turns recent AI news into a personalized daily email digest. It collects
updates from OpenAI, Anthropic, and optional YouTube channels, summarizes them with
Gemini, ranks them for a user profile, and emails the most relevant stories.

## Problem it solves

Following fast-moving AI news across company blogs, research updates, and video
channels is time-consuming. Important updates are easy to miss, while raw feeds
contain more material than most people can read.

Newslytic automates that workflow:

1. Collect recently published AI content.
2. Store new articles and videos in PostgreSQL.
3. Generate concise summaries with Gemini.
4. Rank the summaries against a personal interest profile.
5. Send the highest-ranked items as a readable HTML and plain-text email digest.

## Features

- OpenAI and Anthropic news scraping
- Optional YouTube channel scraping and transcript processing
- PostgreSQL-backed history, so already-processed content is not duplicated
- Gemini-powered summaries, ranking, and personalized email introduction
- HTML and plain-text multipart email delivery via Gmail SMTP by default
- Free-tier safeguards: processes 10 articles per run and spaces Gemini calls to
  stay below common free-tier rate limits

## How it works

```text
Sources -> PostgreSQL -> Gemini summaries -> personalized ranking -> email digest
```

The personal profile used for ranking is in
[`app/profiles/user_profile.py`](app/profiles/user_profile.py).

## Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- Docker Desktop (for PostgreSQL)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)
- A Gmail account with a 16-character App Password, or another SSL-enabled SMTP
  provider

## Setup

### 1. Install dependencies

```powershell
uv sync
```

### 2. Create local configuration

Copy the example file:

```powershell
Copy-Item .env.example .env
```

Set these values in `.env`:

```dotenv
POSTGRES_PASSWORD=choose-a-strong-password
GEMINI_API_KEY=your-gemini-api-key
MY_EMAIL=your-email@gmail.com
APP_PASSWORD=your-16-character-gmail-app-password
```

`APP_PASSWORD` must be a Gmail App Password, not your normal Google password.
Create it from your Google Account security settings after enabling two-step
verification. Never commit `.env` or share its values.

### 3. Free-tier settings

Keep these values if you use Gemini's free tier:

```dotenv
MAX_DIGESTS_PER_RUN=10
GEMINI_MIN_REQUEST_INTERVAL_SECONDS=13
```

This uses about 13 Gemini requests per run: 10 summaries, two ranking calls, and
one email introduction. The run takes roughly three minutes because calls are
spaced to respect the five-requests-per-minute limit.

### 4. Start PostgreSQL

```powershell
docker compose --env-file .env -f docker\docker-compose.yml up -d
```

Check that it is healthy:

```powershell
docker compose --env-file .env -f docker\docker-compose.yml ps
```

## Run the project

Run the full pipeline:

```powershell
uv run python main.py
```

Or use the repository virtual environment directly:

```powershell
.\.venv\Scripts\python.exe main.py
```

Optional arguments set the source lookback window in hours and number of articles
included in the email:

```powershell
uv run python main.py 24 10
```

The pipeline will:

1. Fetch recent source content.
2. Save new content to PostgreSQL.
3. Create up to `MAX_DIGESTS_PER_RUN` summaries.
4. Rank recent summaries for the configured user profile.
5. Send the email digest to `MY_EMAIL`.

## Configuration reference

| Setting | Required | Purpose |
| --- | --- | --- |
| `POSTGRES_USER` | No | PostgreSQL user; defaults to `postgres` |
| `POSTGRES_PASSWORD` | Yes | PostgreSQL password |
| `POSTGRES_DB` | No | Database name; defaults to `ai_news_aggregator` |
| `POSTGRES_HOST` | No | Database host; defaults to `localhost` |
| `POSTGRES_PORT` | No | Database port; defaults to `5432` |
| `DATABASE_URL` | No | Complete PostgreSQL URL; overrides individual database settings |
| `GEMINI_API_KEY` | Yes | Gemini API key |
| `MY_EMAIL` | Yes | Sender and recipient for the digest |
| `APP_PASSWORD` | Yes | Gmail 16-character App Password |
| `SMTP_HOST` | No | SSL SMTP host; defaults to `smtp.gmail.com` |
| `SMTP_PORT` | No | SSL SMTP port; defaults to `465` |
| `YOUTUBE_CHANNELS` | No | Comma-separated YouTube channel IDs |
| `MAX_DIGESTS_PER_RUN` | No | Number of new articles to summarize; defaults to `10` |
| `GEMINI_MIN_REQUEST_INTERVAL_SECONDS` | No | Delay between Gemini calls; defaults to `13` |

## Troubleshooting

### Gemini returns HTTP 429

The free-tier request quota has been reached. Wait for quota reset and run once
per day, or reduce `MAX_DIGESTS_PER_RUN`. Do not run the pipeline repeatedly
while quota is exhausted, since failed requests may also count against it.

### Gmail authentication fails

Confirm `MY_EMAIL` is the Gmail account that created the App Password and that
`APP_PASSWORD` has 16 characters. Regular Google passwords do not work for SMTP.

### PostgreSQL does not connect

Start Docker Desktop, then run the PostgreSQL command above. Verify the container
status with `docker compose ... ps` and confirm `.env` matches the database
settings.

## Tests

Run the automated checks:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Security

- Keep `.env` private; it contains API, database, and email credentials.
- Use an App Password rather than your main Gmail password.
- Rotate keys/passwords immediately if they are exposed.
