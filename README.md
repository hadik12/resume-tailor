# resume tailor

adapts a resume to a specific job posting - re-emphasizing your real experience in the job's language - and writes a matching cover letter and an honest list of gaps, a built-in safeguard flags anything the model might have invented, because a resume tool that hallucinates achievements is worse than useless

## the problem

everyone knows you should tailor your resume to each posting but doing it by hand is slow, so most people send the same generic resume everywhere, and the obvious fix ("ask an llm to rewrite it for this job") has a dangerous failure mode - the model happily adds skills and metrics you don't actually have, which is embarrassing at best and disqualifying in an interview at worst

## what it does

- re-emphasis not invention, gemini reorders and rewords your existing experience to surface what's relevant and mirror the posting's wording, while a strict prompt forbids adding any skill, tool, employer, date or metric that isn't already in the resume
- a fabrication safeguard that actually verifies, every number and technology in the tailored resume has to be backed by the original or it gets flagged, and the check is stem-aware so "REST APIs" -> "RESTful API design" doesn't false-positive but an invented "AWS" or an inflated "95%" does
- an honest gap list, requirements your resume doesn't actually show are reported as gaps instead of being papered over
- a cover letter, tailored to the same posting from the same real material
- flexible input, resume as pdf/md/txt, job posting as a file, a url to scrape, or pasted text

## result

same demo resume tailored to two different postings, for a junior python dev role it leads with api and backend work, for a data analyst role it leads with the data work, using only what's already in the resume

![screenshot](docs/screenshot.png)

on the real output the fabrication check is clean, and when fed a deliberately faked rewrite it catches every invented number and skill (AWS, 40, 95, 12)

## run it

```
pip install -r requirements.txt
cp .env.example .env          # add your GEMINI_API_KEY, free from https://ai.google.dev
python main.py --resume demo_data/john_doe_resume.md --job demo_data/job_junior_python.txt --job-name junior_python
python main.py --resume demo_data/john_doe_resume.md --job demo_data/job_data_analyst.txt --job-name data_analyst
```

`--job` also takes a url or pasted text, output lands in `output/`

## files

```
main.py        cli, report, output files
tailor.py      gemini tailoring with a strict no-fabrication prompt
validator.py   the safeguard, flags numbers/skills not backed by the resume
extractor.py   resume text (pdf/md/txt) + job posting (file/url/text)
```
