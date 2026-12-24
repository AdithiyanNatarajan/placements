from datetime import date

import streamlit as st
from supabase import create_client

db = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

st.title("Placement Tracker")
if not st.user.is_logged_in:
    st.button("Sign in with Google", on_click=st.login)
    st.stop()

email = st.user.email.lower()
if not email.endswith("@rajalakshmi.edu.in"):
    st.error("Please sign in with your college email.")
    st.button("Log out", on_click=st.logout)
    st.stop()

student = db.table("students").upsert(
    {"name": st.user.name, "email": email}, on_conflict="email"
).execute().data[0]

st.caption(f"Signed in as {student['name']}")
st.button("Log out", on_click=st.logout)
can_post = email in st.secrets.get("POSTERS", [])
with st.expander("Add a drive"):
    with st.form("add_drive", clear_on_submit=False):
        company = st.text_input("Company")
        role = st.text_input("Role")
        deadline = st.date_input("Deadline", min_value=date.today())
        eligibility = st.text_input("Eligibility")
        source = st.text_input("Source (email, notice, etc.)")
        submitted = st.form_submit_button("Post", disabled=not can_post)
        if not can_post:
            st.caption("Only approved students can post drives.")

    if submitted:
        if not company.strip() or not role.strip():
            st.error("Company and role are required.")
        else:
            def clean(text):
                return " ".join(text.split()).casefold()

            open_drives = (db.table("drives")
                           .select("company, role")
                           .gte("deadline", date.today().isoformat())
                           .execute().data)
            exists = any(
                clean(d["company"]) == clean(company)
                and clean(d["role"]) == clean(role)
                for d in open_drives
            )

            if exists:
                st.warning("This drive is already listed.")
            else:
                db.table("drives").insert({
                    "company": company.strip(),
                    "role": role.strip(),
                    "deadline": deadline.isoformat(),
                    "eligibility": eligibility.strip(),
                    "source_note": source.strip(),
		    "posted_by": student["id"],
                }).execute()
                st.success("Drive added.")

STATUSES = ["Applied", "Test", "Interview", "Offer", "Rejected"]
today = date.today()

apps = (db.table("applications")
        .select("id, drive_id, status, drives(company, role)")
        .eq("student_id", student["id"])
        .execute().data)
applied = {a["drive_id"] for a in apps}

st.subheader("Open drives")
drives = (db.table("drives").select("*")
          .gte("deadline", today.isoformat())
          .order("deadline")
          .execute().data)
pending = [d for d in drives if d["id"] not in applied]

if not pending:
    st.info("No new drives to apply to.")

for d in pending:
    days_left = (date.fromisoformat(d["deadline"]) - today).days
    with st.container(border=True):
        st.write(f"**{d['company']}**: {d['role']}")
        st.caption(f"Deadline {d['deadline']} | {d['eligibility']} | {d['source_note']}")
        if days_left == 0:
            st.error("Closes today")
        elif days_left == 1:
            st.warning("Closes tomorrow")
        elif days_left <= 7:
            st.warning(f"Closes in {days_left} days")
        if st.button("I'm applying", key=f"apply_{d['id']}"):
            db.table("applications").upsert(
                {"student_id": student["id"], "drive_id": d["id"]},
                on_conflict="student_id,drive_id",
                ignore_duplicates=True,
            ).execute()
            st.rerun()

st.subheader("My applications")
if not apps:
    st.info("Nothing here yet.")

for a in apps:
    new_status = st.selectbox(
        f"{a['drives']['company']}: {a['drives']['role']}",
        STATUSES,
        index=STATUSES.index(a["status"]),
        key=f"status_{a['id']}",
    )
    if new_status != a["status"]:
        db.table("applications").update(
            {"status": new_status, "updated_at": "now()"}
        ).eq("id", a["id"]).execute()
        st.rerun()
