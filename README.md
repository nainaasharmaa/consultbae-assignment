# ConsultBae AI Automation Assignment

## Setup

### Requirements
- Python 3.10+
- Node.js (for n8n, only needed if running the workflow locally)
- ffmpeg (for audio processing in Task 3)

### Task 1 — Merge Pipeline

cd task1_merge
python -m venv venv
venv\Scripts\activate
pip install pandas
python merge.py

This creates `consultbae.db` (SQLite) with a merged `people` table from the 3 source CSVs.

### Task 3 — Audio Submission App

cd task3_audio_app
python -m venv venv
venv\Scripts\activate
pip install streamlit pydub streamlit-mic-recorder
streamlit run app.py

Requires **ffmpeg** installed and added to PATH (used by `pydub` to read/analyze audio). See Stuck Log below for install notes.

The app writes to the same `consultbae.db` from Task 1 (`../task1_merge/consultbae.db`), so Task 1 must be run first. A second page (sidebar → "View Submissions") lists all audio submissions with playback and extracted properties.

### Task 2 — n8n Automation
The workflow was built on **n8n Cloud** (free trial), not a local install — local install failed on this machine due to a Node.js version mismatch and missing Windows build tools (see Stuck Log). The exported workflow JSON is in `task2_automation/skill_tagging_workflow.json` and can be imported into any n8n instance (Import from File).

The workflow:
1. Loads a snapshot of `people` (id, name, skills) from Task 1's database, pasted in as JSON (n8n Cloud can't read a local file directly)
2. Splits the list into individual records
3. Loops through each person one at a time
4. Sends their skills to an LLM (Groq, model `openai/gpt-oss-20b`) with a prompt asking it to assign one category: "automation-heavy", "web dev", "data", "backend", or "testing/QA"
5. Waits a few seconds between calls to stay within the free API rate limit, then loops to the next person

---

## Task 4: Data Issues Report
### 1. Phone number format inconsistent
**Where found:** source1 (Phone column), source3 (Phone Number column)

**Problem:**The same phone number appeared in multiple formats across files — 
with +91 prefix (+919000000254), without prefix (9000000237), with a leading 
zero (09000000287), and with dashes (+91-9000000131). This meant simple string 
matching would fail to recognize these as the same number.
**Fix applied:**Wrote a `normalize_phone()` function (in normalize.py) using 
regex to strip out all non-digit characters, keeping only the last 10 digits 
(removing the +91/91 country code or leading 0). This function was imported 
into merge.py and applied to the phone columns in source1 and source3, so both 
files use one consistent 10-digit format before matching.


### 2. Email case inconsistent
**Where found:** source2 (email_id column)

**Problem:** Same email address written with different casing — e.g. 
`ISHA.CHOPRA95@MAILTEST.EXAMPLE.ORG` vs `isha.chopra95@mailtest.example.org`. 
Email addresses are technically case-insensitive, so this would cause the 
same person to be treated as two different records during matching.

**Fix applied:** Wrote `normalize_email()` in normalize.py which lowercases 
and strips whitespace from every email before comparison. Applied to all 
three sources.

---

### 3. City names inconsistent
**Where found:** All three files (City / location columns)

**Problem:** Same city written in different ways — `GURGAON`, `Gurgaon`, 
`gurugram ` (with trailing space); `Bengaluru`, `bangalore`; `Delhi`, 
`new delhi`, `Delhi NCR`. Left as-is, these would be treated as different 
cities.

**Fix applied:** Wrote `normalize_city()` in normalize.py — lowercases, 
strips whitespace, and maps known aliases (e.g. "gurugram" → "gurgaon", 
"bangalore" → "bengaluru", "new delhi"/"delhi ncr" → "delhi") to a single 
standard name.

---

### 4. Salary/rate values in inconsistent units
**Where found:** source1 (Current CTC column), source2 (rate column)

**Problem:** In source1, some CTC values were raw rupee figures (417964) 
while others were small decimals (4.2, 8.3) that actually represented CTC 
in lakhs, not full rupees. In source2, rate was given inconsistently as 
per-hour (1415/hr) or per-month (15k/month), with no consistent unit.

**Fix applied:** Wrote `normalize_ctc()` in normalize.py — any value under 
100 is treated as lakhs and multiplied by 100000 to get a full rupee figure. 
Rate (source2) was kept as raw text and flagged in this report since 
converting hourly vs monthly pay to one unit needs a policy decision (e.g. 
what "hours/month" assumption to use) which wasn't specified in the brief.

---

### 5. Duplicate row within source1 itself
**Where found:** source1 — "R. Verma" and "Rohit Verma" (same email/phone: 
rohit.verma13@mailtest.example.org, 9000000294) appeared as two separate rows.

**Fix applied:** After normalizing phone and email, used 
`drop_duplicates(subset=["phone_norm","email_norm"])` on source1 before 
matching, so this collapsed into one row automatically.

---

### 6. Suspicious duplicate with altered email
**Where found:** source1 — "Nikhil Chopra" appears twice with the same phone 
(09000000103) but two different emails (nikhil.chopra70@example.com and 
alt.nikhil.chopra70@example.com — note the "alt." prefix).

**Problem:** This looks like a deliberately planted near-duplicate to test 
whether phone-based matching alone would catch it.

**Fix applied:** Since our matching logic checks phone first, both rows 
correctly merged into the same person despite the different email.

---

### 7. Corrupted / shifted row in source2
**Where found:** source2 — one row had its columns shifted, with the 
skill_tags value appearing in the first (email) column: 
`"react, javascript, mysql",ISHA.CHOPRA95@MAILTEST.EXAMPLE.ORG,...`

**Fix applied:** Filtered out any row in source2 where the first column 
doesn't contain "@", since a valid email always does. This dropped the 
corrupted row (a valid duplicate of Isha Chopra already existed elsewhere 
in the file).

---

### 8. Empty row in source2
**Where found:** source2 — one row with all fields blank.

**Fix applied:** Used `df2.dropna(subset=["email_id"])` to drop rows with 
no email before processing.

---

### 9. Status / Verified fields inconsistent casing and format
**Where found:** source2 (status: Active/active/ACTIVE/Inactive/paused), 
source3 (Verified: Y/N/yes/No/Yes)

**Fix applied:** Wrote `normalize_verified()` to convert Y/yes (any case) 
to boolean True, everything else to False. Status (source2) was kept as-is 
since "paused" is a meaningful third state, not just a casing issue — 
flagging it here rather than silently collapsing it into Active/Inactive.

---

### 10. No single common ID across all 3 files
**Where found:** source1 has Email+Phone, source2 has only Email, source3 
has only Phone.

**Problem:** No column is common to all three files, so a simple join 
wasn't possible.

**Fix applied:** Used source1 as a "bridge" — matched source2 to source1 via 
email, and source3 to source1 via phone. Matching priority: phone first 
(more reliable, less prone to typos), falling back to email. Name was 
deliberately NOT used as a matching key since duplicate names (e.g. multiple 
"Arjun Mehta") could cause false merges, and name variations (e.g. "R. Verma" 
vs "Rohit Verma") could cause false splits.

---

## AI Usage

AI tools (Claude) were used throughout this assignment as a guide and code reviewer, not as an autonomous solver. Specific ways AI was used:

- **Choosing the right model for Task 2:** Asked AI which LLM to use for the skill-tagging automation given no paid API access. It recommended Google Gemini first, and after that hit free-tier rate limits repeatedly, recommended Groq as a higher-throughput free alternative. Both model choices were verified by actually running them and checking real output, not taken on faith.
- **Analyzing the CSVs for Task 4:** Asked AI to look through the three raw CSVs and point out inconsistencies (formats, duplicates, corrupted rows). AI's findings were cross-checked manually against the actual CSV rows before writing them into this report, and the fix for each issue was written and tested by me, not copy-pasted blind.
- **Debugging installation/environment errors:** Used AI to interpret long, unfamiliar error logs (npm/gyp build errors, git merge conflicts, pandas install failures) and suggest fixes, which were then run and verified one at a time.

**Suggestions rejected:** AI initially suggested using an entirely separate SQLite database for Task 3's audio submissions. This was rejected because the assignment explicitly requires audio records to link back into the Task 1 database — a separate DB would have technically missed that requirement even though it was simpler to build.

---

## Stuck Log

### 1. Git merge conflict during push
**Problem:** While pushing Task 4 changes, got a "rejected - fetch first" 
error, then a merge conflict in merge.py and normalize.py after pulling.

**What I searched:** Looked up the exact git error messages 
("failed to push some refs", "non-fast-forward").

**What I did:** Ran `git pull origin main --allow-unrelated-histories`, then 
resolved conflicts in VS Code by choosing "Accept Current Change" since my 
local versions were the tested, working versions. Committed the merge and 
pushed again.

**What I'd do differently:** Always `git pull` before starting new work in a 
session, to avoid diverging from remote in the first place.

### 2. ffmpeg not installed for audio processing (Task 3)
**Problem:** `pydub` (used to extract duration, sample rate, bitrate, and 
loudness from audio) needs `ffmpeg` installed on the system — it's not a 
Python package and `pip install` alone doesn't provide it. Without it, audio 
extraction failed with a missing-dependency error.

**What I did:** Downloaded the ffmpeg Windows build separately (gyan.dev), 
extracted it, and manually added its `bin` folder to the Windows PATH 
environment variable (via System Properties → Environment Variables → User 
variables → Path → New). Had to fully restart VS Code afterward for the new 
PATH to be picked up by the terminal.

**What I'd do differently:** Check a library's non-Python system 
dependencies (like ffmpeg) before starting to code against it, not after 
hitting the error.

### 3. Gemini model failures in Task 2 automation
**Problem:** The n8n skill-tagging workflow first used Google Gemini. It 
failed in three different ways in sequence: "service unavailable" (server 
overload on a preview model), then a "model no longer available" error, then 
a hard rate-limit error (free tier only allows 5 requests/minute, but the 
workflow was sending all 55 people at once).

**What I searched:** The exact error text from each failure, and Google's 
Gemini API rate-limit docs (linked directly in the error message).

**What I did:** Switched the underlying model twice (to a currently-supported 
Gemini version, then away from Gemini entirely). Since Gemini's free tier 
rate limit was too restrictive for 55 sequential calls, switched the whole 
node to **Groq** (higher free-tier throughput) using `openai/gpt-oss-20b`. 
Also restructured the workflow from a single "Wait" node (which only waits 
once, not per-item) to a proper Loop Over Items → LLM call → Wait → loop-back 
structure, so each of the 55 requests is spaced out individually instead of 
firing all at once.

**What I'd do differently:** Test the LLM node with 2-3 items first before 
wiring up the full loop over all 55 — would have caught the rate-limit issue 
much earlier.