from datetime import datetime, timedelta, timezone
from typing import Optional

import feedparser
from docling.document_converter import DocumentConverter  # type: ignore[reportMissingImports]
from pydantic import BaseModel


class AnthropicArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None


class AnthropicScraper:
    def __init__(self):
        self.rss_urls = [
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_engineering.xml",
        ]
        self.converter = DocumentConverter()

    def get_articles(self, hours: int = 24) -> list[AnthropicArticle]:
        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(hours=hours)
        articles = []
        seen_guids = set()
        
        for rss_url in self.rss_urls:
            feed = feedparser.parse(rss_url)
            if not feed.entries:
                continue
            
            for entry in feed.entries:
                published_parsed = getattr(entry, "published_parsed", None)
                if not published_parsed:
                    continue
                
                published_time = datetime(*published_parsed[:6], tzinfo=timezone.utc)
                if published_time >= cutoff_time:
                    guid = entry.get("id", entry.get("link", ""))
                    if guid not in seen_guids:
                        seen_guids.add(guid)
                        articles.append(AnthropicArticle(
                            title=entry.get("title", ""),
                            description=entry.get("description", ""),
                            url=entry.get("link", ""),
                            guid=guid,
                            published_at=published_time,
                            category=entry.get("tags", [{}])[0].get("term") if entry.get("tags") else None
                        ))
        
        return articles

    def url_to_markdown(self, url: str) -> Optional[str]:
        try:
            result = self.converter.convert(url)
            return result.document.export_to_markdown()
        except (OSError, RuntimeError, ValueError):
            return None

if __name__ == "__main__":
    scraper = AnthropicScraper()
    articles: list[AnthropicArticle] = scraper.get_articles(hours=168)
    markdown: str = scraper.url_to_markdown(articles[1].url)

    print(markdown)
    
    
# - Implemented AnthropicArticle model for structured article data.
# - Created AnthropicScraper class to handle fetching articles from multiple RSS feeds.
# - Added method to filter articles published within the last specified hours.
# - Included functionality to convert article URLs to Markdown format using DocumentConverter.
# - Added a main execution block for testing the scraper and printing Markdown output.