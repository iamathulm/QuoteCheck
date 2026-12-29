"""The AI agents. They report findings; they never decide an outcome."""

import os

# Stop the library calling out to check for new versions, and printing its banner.
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
