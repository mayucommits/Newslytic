from typing import TypedDict

from app.scrappers.anthropic import AnthropicArticle, AnthropicScraper
from app.scrappers.openai import OpenAIArticle, OpenAIScraper
from app.scrappers.youtube import ChannelVideo, YouTubeScraper
from app.services.config import YOUTUBE_CHANNELS


class ScrapingResults(TypedDict):
    youtube: list[ChannelVideo]
    openai: list[OpenAIArticle]
    anthropic: list[AnthropicArticle]


def run_scrapers(hours: int = 24) -> ScrapingResults:
    youtube_scraper = YouTubeScraper()
    youtube_videos: list[ChannelVideo] = []
    for channel_id in YOUTUBE_CHANNELS:
        youtube_videos.extend(
            youtube_scraper.scrape_channel(channel_id, hours=hours)
        )

    return {
        "youtube": youtube_videos,
        "openai": OpenAIScraper().get_articles(hours=hours),
        "anthropic": AnthropicScraper().get_articles(hours=hours),
    }
