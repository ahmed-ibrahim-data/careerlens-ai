# Git workflow and team contributions

The evaluation looks for **regular commits from all team members**. Commits only count if they reflect real work, so this file gives a plan, not a shortcut.

## Setup (once)
Each member: `git config user.name "Your Name"` and `git config user.email "<the email linked to your GitHub account>"` (otherwise GitHub will not credit the commits). Add everyone as collaborators on the repository.

## Branches and commits
- `main` is always working (CI must pass). Work on branches: `feat/<topic>`, `fix/<topic>`, `docs/<topic>`; open a pull request; **another member reviews** before merging.
- Small commits, written as `type: what changed`, for example `feat: add Arabic labels to results`, `fix: handle empty DOCX`, `docs: add user guide`, `test: cover rate limiting`, `refactor: split analyzer`.

## Suggested ownership (from the proposal's roles)
| Role | Area in the repo | Example real tasks still open |
|---|---|---|
| AI / NLP developer | `ml/` | Try bigrams (`--ngram 2`), tune SGD `alpha`, record training scores, add a test for the ranking metrics |
| Data and evaluation | `ml/skills.py`, `outputs/`, `docs/ML_REPORT.md` | Extend the skill lexicon, evaluate on a few real CVs and document results, error analysis |
| UI/UX designer | `ui/`, `docs/screenshots/` | Usability test with 3 to 5 people and record findings, Arabic/RTL mockups, accessibility review |
| Frontend developer | `ui/index.html`, `tools/` | Improve states and animations, add a print/export view of results, extend the browser test |
| Backend and integration | `app/`, `Dockerfile`, `.github/` | Deploy and document the live URL, add request-size tests, structured error codes |

Everyone: write tests, review pull requests, update docs, and take part in the demo.

## Showing contributions
```bash
git shortlog -sn --all          # commits per author
git log --since="2 weeks ago" --pretty="%h %an %s"
```
GitHub: **Insights > Contributors** and the **Pull requests** tab (reviews).

## Pull request checklist
Tests pass (`python -m unittest discover -s tests`), UI change has a screenshot, docs updated, no secrets or dataset files committed.
