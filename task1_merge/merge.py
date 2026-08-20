import pandas as pd
import sqlite3
from normalize import (
    normalize_phone, normalize_email, normalize_city, normalize_name,
    normalize_verified, normalize_ctc
)

# ---------- Step 1: Load files ----------
df1 = pd.read_csv("source1_naukri_applicants.csv")
df2 = pd.read_csv("source2_gig_workers.csv")
df3 = pd.read_csv("source3_cbnexus_contacts.csv")

# ---------- Step 2: Clean source2 (empty row + corrupted shifted row) ----------
df2 = df2.dropna(subset=["email_id"])
df2 = df2[df2["email_id"].str.contains("@", na=False)]

# ---------- Step 3: Normalize columns ----------
df1["phone_norm"] = df1["Phone"].apply(normalize_phone)
df1["email_norm"] = df1["Email"].apply(normalize_email)
df1["city_norm"] = df1["City"].apply(normalize_city)
df1["name_norm"] = df1["Full Name"].apply(normalize_name)

df2["email_norm"] = df2["email_id"].apply(normalize_email)
df2["city_norm"] = df2["location"].apply(normalize_city)
df2["name_norm"] = df2["worker_name"].apply(normalize_name)

df3["phone_norm"] = df3["Phone Number"].apply(normalize_phone)
df3["city_norm"] = df3["City"].apply(normalize_city)
df3["name_norm"] = df3["Name"].apply(normalize_name)

# ---------- Step 4: Remove duplicates within source1 itself ----------
df1 = df1.drop_duplicates(subset=["phone_norm", "email_norm"], keep="first")

# ---------- Step 5: Matching engine ----------
people = {}

def get_or_create_person(phone, email, name, city):
    if phone:
        for pid, p in people.items():
            if p.get("phone") == phone:
                return pid
    if email:
        for pid, p in people.items():
            if p.get("email") == email:
                return pid
    pid = len(people) + 1
    people[pid] = {"phone": phone, "email": email, "name": name, "city": city}
    return pid

# ---- source1: has both phone + email ----
for _, row in df1.iterrows():
    pid = get_or_create_person(row["phone_norm"], row["email_norm"], row["name_norm"], row["city_norm"])
    people[pid].update({
        "phone": row["phone_norm"] or people[pid].get("phone"),
        "email": row["email_norm"] or people[pid].get("email"),
        "name": row["name_norm"] or people[pid].get("name"),
        "city": row["city_norm"] or people[pid].get("city"),
        "experience_years": row["Experience (Years)"],
        "current_ctc": normalize_ctc(row["Current CTC"]),
        "applied_date": row["Applied Date"],
        "skills_naukri": row["Skills"],
        "source1_match": True,
    })

# ---- source2: has only email ----
for _, row in df2.iterrows():
    pid = get_or_create_person(None, row["email_norm"], row["name_norm"], row["city_norm"])
    people[pid].update({
        "email": row["email_norm"] or people[pid].get("email"),
        "name": people[pid].get("name") or row["name_norm"],
        "city": people[pid].get("city") or row["city_norm"],
        "gig_rate": row["rate"],
        "gig_status": row["status"],
        "skills_gig": row["skill_tags"],
        "source2_match": True,
    })

# ---- source3: has only phone ----
for _, row in df3.iterrows():
    pid = get_or_create_person(row["phone_norm"], None, row["name_norm"], row["city_norm"])
    people[pid].update({
        "phone": row["phone_norm"] or people[pid].get("phone"),
        "name": people[pid].get("name") or row["name_norm"],
        "city": people[pid].get("city") or row["city_norm"],
        "verified": normalize_verified(row["Verified"]),
        "projects_completed": row["Projects Completed"],
        "source3_match": True,
    })

# ---------- Step 6: Check results ----------
print(f"Total unique people found: {len(people)}")
print(f"source1 rows: {len(df1)}, source2 rows: {len(df2)}, source3 rows: {len(df3)}")
print()
print("Sample records:")
for pid in list(people.keys())[:3]:
    print(pid, people[pid])

# ---------- Step 7: Save into SQLite ----------
conn = sqlite3.connect("consultbae.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS people (
    person_id INTEGER PRIMARY KEY,
    name TEXT,
    phone TEXT,
    email TEXT,
    city TEXT,
    experience_years REAL,
    current_ctc INTEGER,
    applied_date TEXT,
    skills_naukri TEXT,
    gig_rate TEXT,
    gig_status TEXT,
    skills_gig TEXT,
    verified INTEGER,
    projects_completed INTEGER,
    source1_match INTEGER,
    source2_match INTEGER,
    source3_match INTEGER
)
""")

for pid, p in people.items():
    cur.execute("""
        INSERT OR REPLACE INTO people 
        (person_id, name, phone, email, city, experience_years, current_ctc, applied_date,
         skills_naukri, gig_rate, gig_status, skills_gig, verified, projects_completed,
         source1_match, source2_match, source3_match)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        pid, p.get("name"), p.get("phone"), p.get("email"), p.get("city"),
        p.get("experience_years"), p.get("current_ctc"), p.get("applied_date"),
        p.get("skills_naukri"), p.get("gig_rate"), p.get("gig_status"), p.get("skills_gig"),
        p.get("verified"), p.get("projects_completed"),
        p.get("source1_match", False), p.get("source2_match", False), p.get("source3_match", False)
    ))

conn.commit()
conn.close()
print("Database created: consultbae.db")