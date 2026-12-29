"""Settings shared by every agent.

Agents are built without a model. It is passed in at run time, so tests can use a
scripted one and the real one comes from settings.
"""

from pydantic_ai import UsageLimits

# The investigator may use tools, so it needs several turns.
INVESTIGATOR_LIMITS = UsageLimits(request_limit=8)
# One answer and at most two corrections.
SINGLE_CALL_LIMITS = UsageLimits(request_limit=3)

# Change this whenever an agent's instructions change, so results can be compared.
PROMPT_VERSION = "1"
