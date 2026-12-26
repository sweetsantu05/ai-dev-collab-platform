"""Map model-written source numbers back to the authorized retrieval set."""

import re

from .ai_provider import ProviderError

REFERENCE = re.compile(r"\[(\d{1,6})\]")
CODE = re.compile(r"```.*?```|~~~.*?~~~|`[^`\n]*`", re.DOTALL)


def verified_citations(answer: str, sources: list[dict]) -> list[dict]:
    citations = []
    seen = set()
    for match in REFERENCE.finditer(CODE.sub("", answer)):
        number = int(match.group(1))
        if not 1 <= number <= len(sources):
            raise ProviderError("The AI provider used an unsupported source citation.")
        if number not in seen:
            source = sources[number - 1]
            citations.append(
                {
                    "number": number,
                    "source_id": source["id"],
                    "kind": source.get("kind", "source"),
                }
            )
            seen.add(number)
    return citations
