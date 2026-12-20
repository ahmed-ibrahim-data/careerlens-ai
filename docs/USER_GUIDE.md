# User guide

## What CareerLens does
It reads your CV, tells you which job fields fit it best, ranks real job postings by match, and shows which skills you already have and which are missing.

## Step by step
1. **Open the website** and choose **Analyze my CV**.
2. **Upload your CV** (PDF, DOCX or TXT, up to 4 MB) or switch to **Paste text** (at least 50 words). No CV at hand? Choose **Use a sample CV**.
3. **Wait a few seconds** while the progress steps run.
4. **Read your results** in the left menu:
   - **Overview**: best job fields, detected skills, best match and CV health.
   - **Job matches**: 24 ranked jobs. Filter by field, sort, or set a minimum match.
   - **Job detail**: how well you fit, skills you show, skills missing, and tips. Choose **Save job** to shortlist.
   - **Skill gaps**: the skills missing most often in your best matches.
   - **CV score**: four scores (Impact, Structure, Skills, Style), the exact lines of your CV to improve with a fix for each, and a checklist.
   - **Saved jobs**: your shortlist (kept in your browser).

## How to read the numbers
| Item | Meaning |
|---|---|
| Best-fit field % | How likely each field fits your CV |
| Match strength | How close a job's text and skills are to your CV. Compare jobs with each other; 100% is not expected. **Not** your chance of being hired |
| Skill coverage | Share of the skills a job lists that were found in your CV |
| Missing skills | Only skills from our list. Add one only if you really have it |
| CV health | Simple checks (contact info, sections, length, numbers), not an ATS test |

## Messages you may see
| Message | What to do |
|---|---|
| This file is not a PDF, DOCX or TXT | Save the CV in one of these formats |
| This file is empty | Choose another file |
| Larger than 4 MB | Compress the file or remove images |
| We could not open this file | Re-export it as PDF or DOCX |
| Fewer than 50 words | If it is a scan, use a text-based PDF or DOCX, or paste the text |
| The analysis did not finish | Try again; your file was not saved |
| Too many requests | Wait a minute |

## Tips
Write the tools you used explicitly (for example Python, Docker, SQL). Add numbers to your results. Use an English CV for best results. Your file is analyzed in memory and not stored.


## Job ad check
Open **Job ad check** (top menu or the results menu). Your CV text is filled in after you analyze a CV, or you can paste it. Paste the full text of a job ad and choose **Check my match**. You get a match strength, the skills you share and the skills to add, the ad's key terms you already use and the ones missing from your CV, and next steps. Use it to tailor your CV to one specific job.

## If the site says it cannot reach the analysis service
The red banner at the top names the cause (for example "You opened the page as a file" or "This website has no analysis API"). Start the server with `python -m app.server` and open http://localhost:8000, or follow the fix shown in the banner and in [DEPLOYMENT.md](DEPLOYMENT.md).


## More features
- **Learning plan**: on the overview, the three skills that would open the most of your top matches, each with a link to an official guide. Skills in the gaps list and in job details are linked the same way (the arrow ↗ means the link opens a guide).
- **Experience fit**: each job shows whether its experience level fits the years found in your CV ("Fits your experience", "Close to your level", "Stretch").
- **Export**: *Export CSV* on Job matches and Saved jobs downloads the list for a spreadsheet. *Download as PDF* on the overview prints the report.
- **Dark mode**: the moon/sun button in the top bar switches the theme and remembers your choice.
