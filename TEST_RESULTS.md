# Validation results - 18 November 2026

## Passed

- 20 regression tests: no libmagic import; invalid/empty/mismatched/oversized inputs; valid DOCX extraction; malformed Groq JSON, first-success/no-retry and invalid-first/retry; safe failure messages; malformed field normalization; PDF output; Moderate feedback visibility; user-scoped repository reads/deletes; numeric history IDs; database failure propagation.
- 28 real integration checks: model startup, Streamlit health, two separate email/password logins, missing/invalid bearer rejection, PDF and DOCX uploads, real ATS and JD results, concurrent health responsiveness, history saving/retrieval and ownership, direct and history PDF reports, cross-user API/report isolation, direct Supabase RLS select/insert denial, anonymous denial, token refresh and invalid-file rejection.
- Latest PDF: 5.53 seconds, ATS 66.7/100, JD 48.0%; DOCX: 4.06 seconds, ATS 66.7/100, JD 48.0%. Each returned actionable keyword-gap feedback. These values are examples, not fixed expected outputs. Earlier runs varied with LLM extraction.
- Nine Streamlit harness checks: four public views; actual password form login; signed-in scorer and history; Analyze Resume button making a real backend request; Generate PDF Report button making a real backend request. The analysis harness supplies a fictional file object in place of the file chooser; it tests the UI/backend chain but not the browser file-selection mechanism.
- Google OAuth: provider account chooser reached, owner completed account selection, callback returned to `http://localhost:8501/` with signed-in account visible and code query removed.
- One-click batch invoked successfully from project root after stopping ATS services, then from another working directory. Repeated start reused healthy services. Both service health endpoints passed.
- `pip check`: no broken requirements. Python syntax checked across 41 source/test files at audit time. Credential-value scan: zero matches in publishable source/docs/config. `.env`, credentials, environments, audit checkout, logs and test artifacts excluded from Git and Docker build context.
- Portable reports rendered to PNG and reviewed. Native WeasyPrint is no longer required. Report grammar status explicitly says no assessment performed.

## Audit and fixes

The magic crash was reproduced in an isolated process: Windows fatal access violation while ctypes loaded libmagic, followed by import failure. Removed its import/dependency and uninstalled python-magic from `.venv311`. Validation uses PDF signatures and DOCX ZIP members, extension matching, size limits and archive expansion/encryption checks.

Fixed inverted Groq resume JSON condition, bounded request timeout, JSON object mode, single JSON retry, malformed field cleanup, and private-text-safe errors. Transport retries are disabled to avoid stacking retries beyond the frontend deadline. Default model `openai/gpt-oss-20b` passed real calls.

Moved blocking PDF extraction/ML analysis/report generation to worker threads. Corrected missing response strengths/suggestions, added targeted JD-gap feedback, made Moderate feedback visible, removed false perfect-grammar bonus and hard-coded clean-grammar report. Replaced the shared frontend auth singleton with per-session clients, isolated/expired PKCE state, added access-token refresh and logout cleanup. History failures are visible rather than silently appearing saved. Numeric database IDs are normalized; history report controls were added. HTML templates escape user text and PDF export fetches no external resources.

Downloaded original upstream commit `c5b6b6dcb01825f9edfafa148a517842ca6a2065` into ignored `.audit/upstream`. Initial comparison: 36 modified text files, 2 identical and 6 absent local files. Restored recommendation_engine.py and four frontend package markers; wrote local documentation in place of missing README. Notebook research files are not runtime dependencies. Current folder has no Git metadata; no commit/push was performed.

## Explicit limits

- Database policy changes were declined and were not applied. RLS remains enabled with no client policies. History uses the original backend service-key design with verified user identity and mandatory ownership filters. Live and mocked ownership tests passed. No records or credentials were deleted or rotated. Two fictional test accounts and their analysis records remain; local test credentials are ignored in `.local/`.
- Confirmation-email delivery and the actual email-link callback with a real inbox were not tested. Test users were admin-confirmed without disabling confirmation globally.
- The browser file-chooser automation stalled, then Chrome automation detached. Full pointer-driven browser upload-to-download could not be completed. Real multipart uploads and Streamlit analysis/report buttons passed separately as described above.
- No literal Windows reboot; cold service restart and directory-independent launcher were tested.
- No live deletion tests; deletion filter/error behavior is covered with mocks. History currently returns the most recent 100 analyses.
- Grammar/location checks and OCR for scanned PDFs are unavailable. Legacy DOC must be converted. Scores use text/heuristic structure rather than a complete visual-layout analysis.
- OAuth/email PKCE state requires one frontend process, expires in 15 minutes and is lost on restart. Refreshing/reopening the page may require login again.
- Docker/Compose configurations are prepared but Docker was unavailable for a build. Public hosting was not deployed or charged. Source redistribution permission, Linux build verification, target-host auth tests and abuse controls remain release gates.
- PyPDF2 emits a deprecation warning; both live PDF extraction and export tests pass.

Machine-readable results: `test_artifacts/integration-results.json`, `ui-results.json`, `source-audit.json` and `memory-usage.json`. Reports and fictional sample resumes are in the same ignored directory.
