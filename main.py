import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.daily_runner import run_daily_pipeline
from app.agent.gemini_client import GeminiAuthenticationError


def main(hours: int = 24, top_n: int = 10):
    return run_daily_pipeline(hours=hours, top_n=top_n)


if __name__ == "__main__":
    hours = 24
    top_n = 10
    
    if len(sys.argv) > 1:
        hours = int(sys.argv[1])
    if len(sys.argv) > 2:
        top_n = int(sys.argv[2])
    
    try:
        result = main(hours=hours, top_n=top_n)
    except GeminiAuthenticationError as error:
        print(error)
        exit(1)
    print(result)
    exit(0 if result["success"] else 1)

