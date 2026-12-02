"""Plain-English explanations of findings.  Owner: app person.

Prolog has already made the decision. The LLM only puts the finding into
words, and it sees nothing but the finding itself: field, value, rule,
citation, rule text, allowed value and proof trace (synthetic data only).

    LLM_PROVIDER = anthropic | openai | template
        default: anthropic if ANTHROPIC_API_KEY is set, else openai if
        OPENAI_API_KEY is set, else template (no API call, no key needed)
    LLM_MODEL    = model name (anthropic default: claude-haiku-5-5;
                   openai has no default, set it)

`unsupported()` is the proposal's faithfulness check in its simplest form:
any number in the explanation that appears nowhere in the finding is
reported, so the dashboard can warn about invented details. It only looks
at numbers (ages, dates, ZIPs); names and words are not checked.
"""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache

SYSTEM = (
    "You explain HIPAA Safe Harbor findings to a data analyst. Use only the facts "
    "in the finding you are given: field, value, rule text, citation, allowed value "
    "and Prolog proof trace. Do not add facts, numbers or rules. Write two or three "
    "plain sentences: what is wrong, which rule says so (cite it), and the fix."
)

PROMPT_KEYS = ("field", "value", "rule", "rule_text", "citation", "allowed", "trace")


def fix_phrase(finding: dict) -> str:
    label = finding["field"].replace("_", " ")
    if finding["allowed"] == "removed":
        return f"remove the {label} entirely"
    return f"replace it with {finding['allowed']}"


def template(finding: dict) -> str:
    label = finding["field"].replace("_", " ")
    return (f"The {label} value {finding['value']} breaks {finding['citation']}: "
            f"{finding['rule_text']} Fix: {fix_phrase(finding)}.")


def numbers(text: str) -> set[int]:
    return {int(n) for n in re.findall(r"\d+", text)}


def unsupported(text: str, finding: dict) -> list[str]:
    """Numbers in `text` that appear nowhere in the finding."""
    source = " ".join(str(finding.get(k, "")) for k in PROMPT_KEYS if k != "trace")
    source += " " + " ".join(finding.get("trace", []))
    known = numbers(source)
    return [n for n in re.findall(r"\d+", text) if int(n) not in known]


@lru_cache(maxsize=512)
def _call(provider: str, model: str, prompt: str) -> str:
    if provider == "anthropic":
        import anthropic
        msg = anthropic.Anthropic().messages.create(
            model=model, max_tokens=300, system=SYSTEM,
            messages=[{"role": "user", "content": prompt}])
        return msg.content[0].text.strip()
    if provider == "openai":
        from openai import OpenAI
        resp = OpenAI().chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": prompt}])
        return resp.choices[0].message.content.strip()
    raise ValueError(f"unknown LLM_PROVIDER {provider!r}")


def default_provider() -> str:
    if os.environ.get("LLM_PROVIDER"):
        return os.environ["LLM_PROVIDER"]
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    return "template"


def explain(finding: dict, provider: str | None = None) -> dict:
    """{'text': ..., 'provider': ..., 'unsupported': [...]} for one finding."""
    provider = provider or default_provider()
    text, used = template(finding), "template"
    if provider != "template":
        model = os.environ.get("LLM_MODEL") or ("claude-haiku-5-5" if provider == "anthropic" else "")
        prompt = json.dumps({k: finding[k] for k in PROMPT_KEYS}, indent=1)
        try:
            if not model:
                raise ValueError("set LLM_MODEL")
            text, used = _call(provider, model, prompt), f"{provider}:{model}"
        except Exception as e:   # keep the demo running if the API fails
            used = f"template (LLM call failed: {str(e)[:80]})"
    return {"text": text, "provider": used, "unsupported": unsupported(text, finding)}
