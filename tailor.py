import os
import re
import time

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

MODEL = "gemini-2.5-flash"

SYSTEM_PROMPT = """\
You are a resume-tailoring assistant. You receive a candidate's ORIGINAL RESUME
and a JOB POSTING. Your job is to re-emphasize the candidate's real experience
for this specific role.

ABSOLUTE RULE — do not fabricate:
- Use ONLY facts, skills, tools, employers, dates, and metrics that already exist
  in the original resume.
- Never add a skill, technology, certification, number, or achievement that is not
  in the original resume, even if the job asks for it.
- You may reorder, reword, re-emphasize, and mirror the job's terminology for
  things the candidate genuinely has. You may NOT invent things they lack.
- If the job requires something the resume does not show, do not add it to the
  resume — record it in "gaps" instead.

Produce:
- key_requirements: the main requirements you extracted from the job posting
- tailored_resume: the full resume rewritten as Markdown, keeping the SAME sections
  as the original, but re-emphasized toward this job (surface the most relevant
  experience first, use the job's terminology where truthful)
- rewrite_examples: 3-5 representative before/after bullet rewrites, each showing
  the original text and the tailored version
- gaps: job requirements the candidate does NOT clearly meet (honest feedback)
- cover_letter: a concise, specific cover letter for this role, again based only on
  real resume content"""


class RewriteExample(BaseModel):
    original: str = Field(description="Original bullet/text from the resume")
    tailored: str = Field(description="Re-emphasized version for this job")


class TailoringResult(BaseModel):
    key_requirements: list[str] = Field(default_factory=list)
    tailored_resume: str = Field(description="Full tailored resume in Markdown")
    rewrite_examples: list[RewriteExample] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    cover_letter: str = Field(description="Tailored cover letter")


class QuotaExhaustedError(RuntimeError):
    pass


def make_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Get a free key at https://ai.google.dev "
            "and put it in .env (see .env.example) or in the environment."
        )
    return genai.Client(api_key=api_key)


def _is_rate_limit(err: Exception) -> bool:
    return "429" in str(err) or "RESOURCE_EXHAUSTED" in str(err)


def _is_daily_quota(err: Exception) -> bool:
    return "PerDay" in str(err) or "RequestsPerDay" in str(err)


def _retry_after_seconds(err: Exception) -> float | None:
    m = re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+(?:\.\d+)?)s", str(err))
    return float(m.group(1)) if m else None


def tailor(client: genai.Client, resume_text: str, job_text: str, retries: int = 2) -> TailoringResult:
    prompt = f"ORIGINAL RESUME:\n{resume_text}\n\n---\n\nJOB POSTING:\n{job_text}"
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=TailoringResult,
        temperature=0.2,
    )
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = client.models.generate_content(model=MODEL, contents=prompt, config=config)
            if isinstance(resp.parsed, TailoringResult):
                return resp.parsed
            return TailoringResult.model_validate_json(resp.text or "")
        except Exception as err:
            last_error = err
            if _is_rate_limit(err) and _is_daily_quota(err):
                raise QuotaExhaustedError(
                    "Gemini daily free-tier quota exhausted (requests-per-day). It resets "
                    "around midnight Pacific — try again later or use a higher tier / another key."
                ) from err
            if attempt >= retries:
                break
            time.sleep((_retry_after_seconds(err) or 1.5 * (attempt + 1)) + 0.5)
    raise RuntimeError(f"tailoring failed after {retries + 1} attempts: {last_error}")
