import argparse
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

import validator
from extractor import extract_resume, load_job
from tailor import QuotaExhaustedError, make_client, tailor


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "job"


def job_label(args) -> str:
    if args.job_name:
        return slugify(args.job_name)
    p = Path(args.job)
    return slugify(p.stem) if p.is_file() else "job"


def print_report(result, resume_warn, cover_warn) -> None:
    w = 72
    print("=" * w)
    print("KEY REQUIREMENTS EXTRACTED FROM THE JOB")
    print("-" * w)
    for r in result.key_requirements:
        print(f"  • {r}")

    print("\n" + "=" * w)
    print("HOW YOUR EXPERIENCE WAS RE-EMPHASIZED (before → after)")
    print("-" * w)
    for ex in result.rewrite_examples:
        print(f"  – {ex.original}")
        print(f"    → {ex.tailored}\n")

    print("=" * w)
    print("GAPS — requirements your resume does NOT clearly show (be honest)")
    print("-" * w)
    for g in result.gaps:
        print(f"  ⚠ {g}")
    if not result.gaps:
        print("  (none — your resume covers the stated requirements)")

    print("\n" + "=" * w)
    print("FABRICATION CHECK (safeguard: nothing invented beyond your resume)")
    print("-" * w)
    if not validator.has_warnings(resume_warn):
        print("  ✔ Tailored resume: no numbers or skills found that aren't in your original.")
    else:
        print("  ✖ Tailored resume contains items NOT in your original — verify these:")
        if resume_warn["numbers"]:
            print(f"      numbers:  {', '.join(resume_warn['numbers'])}")
        if resume_warn["acronyms"]:
            print(f"      skills:   {', '.join(resume_warn['acronyms'])}")
    if validator.has_warnings(cover_warn):
        extras = cover_warn["numbers"] + cover_warn["acronyms"]
        print(f"  ⓘ Cover letter mentions (check they're fair): {', '.join(extras)}")
    print("=" * w)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tailor a resume to a job posting, no fabrication.")
    parser.add_argument("--resume", required=True, help="resume file (.pdf/.md/.txt)")
    parser.add_argument("--job", required=True, help="job posting: file path, URL, or literal text")
    parser.add_argument("--job-name", default=None, help="label used in output filenames")
    parser.add_argument("--output-dir", default="output", help="where to write tailored files")
    args = parser.parse_args()

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")

    load_dotenv()
    client = make_client()

    resume_text = extract_resume(args.resume)
    job_text = load_job(args.job)
    print(f"Resume: {len(resume_text.split())} words · Job posting: {len(job_text.split())} words\n")

    print("Tailoring with Gemini...")
    try:
        result = tailor(client, resume_text, job_text)
    except QuotaExhaustedError as err:
        sys.exit(f"[STOP] {err}")

    resume_warn = validator.check(result.tailored_resume, [resume_text])
    cover_warn = validator.check(result.cover_letter, [resume_text, job_text])

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    label = job_label(args)
    resume_path = out_dir / f"tailored_resume_{label}.md"
    cover_path = out_dir / f"cover_letter_{label}.md"
    resume_path.write_text(result.tailored_resume, encoding="utf-8")
    cover_path.write_text(result.cover_letter, encoding="utf-8")

    print()
    print_report(result, resume_warn, cover_warn)
    print(f"\nWritten:\n  {resume_path}\n  {cover_path}")


if __name__ == "__main__":
    main()
