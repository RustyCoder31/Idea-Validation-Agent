# Task 7 — Leads

This part of ProofLoop remembers **who we might talk to**, **where we found them**, and **which validation run they belong to**.

## Like I am 10

Imagine a school with one big address book. Every person we might contact gets one page in that book (that is the `leads` table). Next to each page we keep a sticky note that says where we found the person, for example "found on Apollo on Tuesday" (that is `lead_sources`). When we start a new experiment, we write down which pages from the book are taking part in it, and how well each person fits our ideal customer, as a score from 0 to 1 (that is `run_leads`). The same person can never have two pages in the same book, even if somebody types their email with capital letters. And the same person can never be added twice to the same experiment.

## Flowchart 1 — Who connects to whom

```mermaid
flowchart LR
    ws1["workspaces<br/>workspace.py"]
    run1["validation_runs<br/>validation_run.py"]
    list1["lead_lists<br/>lead_list.py"]
    lead1["leads<br/>lead.py"]
    src1["lead_sources<br/>lead_source.py"]
    runlead1["run_leads<br/>run_lead.py"]

    lead1 -->|"workspace_id"| ws1
    src1 -->|"workspace_id"| ws1
    runlead1 -->|"workspace_id"| ws1
    src1 -->|"lead_id"| lead1
    runlead1 -->|"lead_id"| lead1
    runlead1 -->|"validation_run_id"| run1
    runlead1 -.->|"lead_list_id"| list1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class ws1,run1,list1 essa;
    class lead1,src1,runlead1 ours;
```

The dashed arrow means the link is optional (`lead_list_id` may be empty).

## Flowchart 2 — How a piece of data travels

```mermaid
flowchart TD
    s1["Step 1: A lead finder returns a person"]
    s2["Step 2: leads gets one row<br/>email is also saved trimmed and lower-case"]
    s3["Step 3: lead_sources gets one row<br/>what the finder returned is kept as is"]
    s4["Step 4: run_leads gets one row<br/>links the person to this validation run"]
    s5["Step 5: ICP score is saved<br/>a number from 0 to 1"]
    s6["Step 6: Founder approves a lead list version<br/>run_leads.lead_list_id remembers which one"]
    r1{"Safety rule: same email in another case<br/>in the same workspace?"}
    r2{"Safety rule: this person already<br/>in this run?"}
    r3{"Safety rule: score between 0 and 1?"}
    stop1["Rejected by the database"]

    s1 --> s2
    s2 --> r1
    r1 -->|"yes"| stop1
    r1 -->|"no"| s3
    s3 --> s4
    s4 --> r2
    r2 -->|"yes"| stop1
    r2 -->|"no"| s5
    s5 --> r3
    r3 -->|"no"| stop1
    r3 -->|"yes"| s6

    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class s2,s3,s4,s5,s6 ours;
```

## Files in this pull request

**`backend/app/models/lead.py`** (table `leads`)
- Why it exists: one place for every person we might contact, so we never keep two copies of the same person.
- What is inside: first and last name, email, a cleaned copy of the email (`email_normalized`, trimmed and lower-case, kept in sync automatically), LinkedIn address, company, job title, country, status. Two people in the same workspace cannot share a cleaned email or a LinkedIn address.
- What it connects to: `workspaces` (through `workspace_id`). `lead_sources` and `run_leads` point to it.

**`backend/app/models/lead_source.py`** (table `lead_sources`)
- Why it exists: to remember where a lead came from, so we can check it later.
- What is inside: the source type (for example `apollo`), an optional web address, the raw answer from the source (never empty, at worst `{}`), and the time it was captured.
- What it connects to: `leads` (`lead_id`) and `workspaces` (`workspace_id`).

**`backend/app/models/run_lead.py`** (table `run_leads`)
- Why it exists: the same person can take part in many runs, so "who is in which run" is its own table.
- What is inside: the ICP score (0 to 1, optional), a status (discovered, qualified, approved, rejected), and a pointer to the approved lead list version it came from (optional).
- What it connects to: `validation_runs` (`validation_run_id`), `leads` (`lead_id`), `lead_lists` (`lead_list_id`), `workspaces` (`workspace_id`).

**`backend/app/models/__init__.py`** (existing file, only our lines added)
- Why it exists: makes the new models known to the app and to Alembic.

**`backend/migrations/versions/186e6134efd9_add_leads_lead_sources_and_run_leads.py`**
- Why it exists: creates the three tables in the database. It follows Essa's last migration `431248a9acc3`.

## Rules the database enforces

- Same email (ignoring capital letters and spaces) twice in one workspace is refused. Test: `test_duplicate_email_in_other_case_is_rejected_in_same_workspace`.
- The same email in a different workspace is fine. Test: `test_same_email_is_allowed_in_another_workspace`.
- Leads with no email never clash with each other. Test: `test_leads_without_email_do_not_clash`.
- The same LinkedIn address twice in one workspace is refused. Test: `test_duplicate_linkedin_url_is_rejected_in_same_workspace`.
- A person cannot be added twice to the same run. Test: `test_run_lead_cannot_be_added_twice_for_same_run_and_lead`.
- An ICP score above 1 (or below 0) is refused. Test: `test_icp_score_above_one_is_rejected` (and `test_icp_score_inside_range_is_accepted` for the good case).
- The cleaned email follows the email automatically. Test: `test_email_is_normalized_automatically`.
- A lead source starts with an empty payload and a capture time. Test: `test_lead_source_stores_payload_and_defaults`.

## Questions Essa may ask

- Why does `run_leads.lead_list_id` use `SET NULL`? If a lead list version is ever removed, we keep the run record and only lose the pointer.
- Why no check on the status columns? Your existing tables do not have one either; we kept the same style here. A later pull request can add them for all tables together.
- A lead's workspace and the run's workspace are not compared by the database yet. That belongs to Task 12 (composite workspace constraints).
