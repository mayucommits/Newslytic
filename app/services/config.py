import os

from dotenv import load_dotenv

load_dotenv()

YOUTUBE_CHANNELS = [
    channel.strip()
    for channel in os.getenv("YOUTUBE_CHANNELS", "").split(",")
    if channel.strip()
]
