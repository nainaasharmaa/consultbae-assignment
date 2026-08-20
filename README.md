# ConsultBae AI Automation Assignment

## Setup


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