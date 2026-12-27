"""Calls the Claude API."""

import anthropic


class ModelError(Exception):
    """A message that is safe to show to the user."""


class Claude:
    is_demo = False

    def __init__(self, client: anthropic.Anthropic | None = None):
        self.client = client or anthropic.Anthropic()

    def create(self, variant, messages, tools):
        try:
            return self.client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                model=variant.model,
                max_tokens=4000,
                system=variant.system,
                output_config={"effort": "low"},
                tools=tools,
                messages=messages,
            )
        except anthropic.AuthenticationError as error:
            raise ModelError("The API key was rejected. Check ANTHROPIC_API_KEY.") from error
        except anthropic.RateLimitError as error:
            raise ModelError("Too many requests. Wait a moment and try again.") from error
        except anthropic.APIConnectionError as error:
            raise ModelError("Could not reach the AI service. Check your connection.") from error
        except anthropic.APIStatusError as error:
            raise ModelError(f"The AI service returned an error ({error.status_code}).") from error
        except TypeError as error:
            # The SDK raises this when no credentials are configured.
            raise ModelError("No API key found. Set ANTHROPIC_API_KEY or start with --demo.") from error
