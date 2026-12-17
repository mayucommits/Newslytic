import os

from dotenv import load_dotenv

load_dotenv()

from app.database.connection import engine
from app.database.models import Base
from app.database.repository import Repository
from app.runner import run_scrapers
from app.services.process_anthropic import process_anthropic_markdown
from app.services.process_curator import curate_digests
from app.services.process_digest import process_digests
from app.services.process_email import send_digest_email

DEFAULT_MAX_DIGESTS_PER_RUN = 10


def _validate_configuration() -> None:
    required = ("GEMINI_API_KEY", "MY_EMAIL", "APP_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            "Missing required .env settings for the full pipeline: "
            + ", ".join(missing)
        )


def _max_digests_per_run() -> int:
    raw_value = os.getenv("MAX_DIGESTS_PER_RUN", str(DEFAULT_MAX_DIGESTS_PER_RUN))
    try:
        value = int(raw_value)
    except ValueError as error:
        raise RuntimeError("MAX_DIGESTS_PER_RUN must be a positive integer") from error
    if value < 1:
        raise RuntimeError("MAX_DIGESTS_PER_RUN must be a positive integer")
    return value


def run_daily_pipeline(hours: int = 24, top_n: int = 10) -> dict:
    _validate_configuration()
    Base.metadata.create_all(engine)

    scraped = run_scrapers(hours=hours)
    repository = Repository()
    stored = {
        "youtube": repository.bulk_create_youtube_videos(
            [video.model_dump() for video in scraped["youtube"]]
        ),
        "openai": repository.bulk_create_openai_articles(
            [article.model_dump() for article in scraped["openai"]]
        ),
        "anthropic": repository.bulk_create_anthropic_articles(
            [article.model_dump() for article in scraped["anthropic"]]
        ),
    }

    markdown = process_anthropic_markdown()
    # The free Gemini tier allows 20 requests per day.  Each digest costs one
    # request, and curation plus the email introduction cost three more.
    # Keep the default below that limit while leaving room for future changes.
    digests = process_digests(limit=_max_digests_per_run())
    curation = curate_digests(hours=hours)
    email = send_digest_email(hours=hours, top_n=top_n)

    return {
        "success": email["success"],
        "scraped": {source: len(articles) for source, articles in scraped.items()},
        "stored": stored,
        "markdown": markdown,
        "digests": digests,
        "curation": curation,
        "email": email,
    }
