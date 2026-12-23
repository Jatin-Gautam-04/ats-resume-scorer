# 📄 ATS Resume Scorer

**Compare a resume with a job description and see which skills match, what is missing, and where to improve.**

`Python 3.11` · `FastAPI` · `Streamlit` · `Sentence Transformers` · `Groq` · `Supabase`

## ✨ Features

- **Resume analysis** — Upload a text-based PDF or DOCX and view a breakdown of the resume score.
- **Job matching** — Compare the resume with a job description using semantic similarity and fuzzy keyword matching.
- **Actionable feedback** — See matched skills, missing keywords, and suggested improvements.
- **Reports and history** — Sign in to revisit analysis history and download PDF reports.

## 🧩 How it works

```mermaid
flowchart LR
    A[Resume and job description] --> B[Streamlit]
    B --> C[FastAPI]
    C --> D[Text extraction and Groq parsing]
    D --> E[Semantic and keyword matching]
    E --> F[Feedback and PDF reports]
    E --> G[User-scoped Supabase history]
```

## 🚀 Run locally on Windows

**Requirements** — Python 3.11, a Supabase project, and a Groq API key.

1. Clone this repository and open PowerShell in the project folder.
2. Create the Python environment and install dependencies.

   ```powershell
   py -3.11 -m venv .venv311
   .\.venv311\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv311\Scripts\python.exe -m spacy download en_core_web_md
   Copy-Item .env.example .env
   ```

3. Fill in `.env` locally. Set up the analysis table with [`supabase/000_schema.sql`](supabase/000_schema.sql) in a new Supabase project. Keep the service-role key on the backend. If enabling Google sign-in, configure the Supabase redirect URL as described in [Deployment](DEPLOYMENT.md).
4. Start both services and open the app.

   ```powershell
   .\START_ATS.bat
   ```

   Streamlit runs at [localhost:8501](http://localhost:8501). FastAPI runs at [localhost:8000](http://localhost:8000).

## 🧪 Try an analysis

1. Sign in and open **ATS Scorer**.
2. Upload a text-based PDF or DOCX resume up to 5 MB. Use a fictional resume when demonstrating the app.
3. Enable **Job Description Comparison**, paste a description, and select **Analyze Resume**.
4. Review the score breakdown and skill gaps, then generate the PDF report or reopen the analysis from **History**.

The app sends resume and job-description text to Groq and stores structured results in Supabase. Scores are heuristic estimates. Scanned PDFs need OCR before upload.

## 🔧 Improvements in this version

- Validated document format and size before parsing PDF and DOCX uploads.
- Improved handling of malformed Groq responses and added job-specific skill-gap feedback.
- Added PDF export from saved analyses and improved user-specific history access.
- Added a Windows launcher that starts both services and waits for them before opening the app.

## ✅ Validation

The project recorded **20 regression tests** and **28 integration checks** covering uploads, scoring, history, account isolation, and PDF export. See [Validation results](TEST_RESULTS.md) for the scope and limitations of those runs.

```powershell
.\.venv311\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv311\Scripts\python.exe -m pytest -q
```

## 📁 Project structure

| Path | Purpose |
| --- | --- |
| `backend/` | FastAPI routes, document parsing, scoring, and PDF export |
| `frontend/` | Streamlit pages, feedback components, and history |
| `supabase/` | Database schema and SQL configuration |
| `tests/` | Regression tests |

