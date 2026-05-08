import time
import anthropic
from config import Config


class ClaudeClient:
    """Wrapper around the Anthropic API with automatic retry on server errors."""

    MAX_RETRIES = 3
    RETRY_DELAYS = [5, 15, 30]  # Seconds to wait between retries

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)
        self.model = Config.CLAUDE_MODEL

    def generate(self, prompt: str, system: str = "", max_tokens: int = 4096) -> str:
        """Send a prompt to Claude with automatic retry on 500/529 errors."""
        messages = [{"role": "user", "content": prompt}]
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.messages.create(**kwargs)
                return response.content[0].text

            except anthropic.InternalServerError as e:
                # 500 errors — Anthropic server issue, retry
                delay = self.RETRY_DELAYS[min(attempt, len(self.RETRY_DELAYS) - 1)]
                print(f"    Anthropic server error (500). Retrying in {delay}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(delay)

            except anthropic.APIStatusError as e:
                if e.status_code == 529:
                    # Overloaded — retry with longer delay
                    delay = self.RETRY_DELAYS[min(attempt, len(self.RETRY_DELAYS) - 1)] * 2
                    print(f"    Anthropic overloaded (529). Retrying in {delay}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                    time.sleep(delay)
                elif e.status_code == 429:
                    # Rate limited — wait and retry
                    delay = 30
                    print(f"    Rate limited (429). Waiting {delay}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                    time.sleep(delay)
                else:
                    raise  # Other errors shouldn't be retried

            except anthropic.APIConnectionError:
                delay = self.RETRY_DELAYS[min(attempt, len(self.RETRY_DELAYS) - 1)]
                print(f"    Connection error. Retrying in {delay}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(delay)

        # Final attempt — let it raise if it fails
        response = self.client.messages.create(**kwargs)
        return response.content[0].text

    def generate_with_context(
        self, system: str, messages: list[dict], max_tokens: int = 4096
    ) -> str:
        """Send a multi-turn conversation with retry logic."""
        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens,
                    system=system,
                    messages=messages,
                )
                return response.content[0].text

            except (anthropic.InternalServerError, anthropic.APIConnectionError):
                delay = self.RETRY_DELAYS[min(attempt, len(self.RETRY_DELAYS) - 1)]
                print(f"    Server error. Retrying in {delay}s... (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(delay)

            except anthropic.APIStatusError as e:
                if e.status_code in (429, 529):
                    delay = 30
                    print(f"    Rate limited/overloaded. Waiting {delay}s...")
                    time.sleep(delay)
                else:
                    raise

        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        )
        return response.content[0].text
