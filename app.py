from datetime import date

import streamlit as st
from supabase import create_client

db = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

st.title("Placement Tracker")

with st.expander("Add a drive"):
    with st.form("add_drive", clear_on_submit=False):
        company = st.text_input("Company")
        role = st.text_input("Role")
        deadline = st.date_input("Deadline", min_value=date.today())
        eligibility = st.text_input("Eligibility")
        source = st.text_input("Source (email, notice, etc.)")
        submitted = st.form_submit_button("Post")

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
                }).execute()
                st.success("Drive added.")

st.subheader("Open drives")
drives = (db.table("drives")
          .select("company, role, deadline, eligibility, source_note")
          .gte("deadline", date.today().isoformat())
          .order("deadline")
          .execute().data)

if drives:
    st.dataframe(drives, hide_index=True)
else:
    st.info("No drives yet.")