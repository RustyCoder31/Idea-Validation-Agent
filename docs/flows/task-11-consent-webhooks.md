# Task 11 (half) — Consent records and webhook events

This part of ProofLoop remembers **what each person agreed to** and **every message that outside services send us**, without ever losing or doubling anything.

## Like I am 10

Think of a visitors' sign-in book at a school gate. When someone says "yes, you may email me", we write a new line in the book. We never erase or change old lines. If they change their mind, we write a new line that says so. If we do not know whether they agreed, the line says "unknown", and "unknown" always counts as "no". Next to the gate there is also a mailbox where delivery companies drop notes. Sometimes the same note arrives twice. The mailbox keeps only one copy of each note, so we never act on it twice. Finally, the school will not let anyone throw away the whole sign-in book while it still has lines in it.

## Flowchart 1 — Who connects to whom

```mermaid
flowchart LR
    ws1["workspaces<br/>workspace.py"]
    lead1["leads<br/>lead.py"]
    cons1["consent_records<br/>consent_record.py"]
    hook1["webhook_events<br/>webhook_event.py"]

    lead1 -->|"workspace_id"| ws1
    cons1 -->|"workspace_id"| ws1
    cons1 -->|"lead_id"| lead1
    hook1 -.->|"workspace_id"| ws1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class ws1 essa;
    class lead1,cons1,hook1 ours;
```

The dashed arrow means `webhook_events.workspace_id` may be empty: a provider calls us before we know the workspace. `leads` is from Task 7 and is drawn blue because it is ours.

## Flowchart 2 — How a piece of data travels

```mermaid
flowchart TD
    s1["Step 1: A lead is saved in leads"]
    s2["Step 2: consent_records gets a row<br/>status is unknown unless we were told otherwise"]
    s3["Step 3: Lead replies or changes their mind"]
    s4["Step 4: consent_records gets a NEW row<br/>the old row is never edited"]
    s5["Step 5: A provider sends a webhook"]
    r1{"Safety rule: have we already stored<br/>this provider and event id?"}
    s6["Step 6: webhook_events gets one row<br/>workspace may be empty at first"]
    s7["Step 7: Later the event is processed<br/>processing_status and processed_at are updated"]
    stop1["Duplicate ignored by the database"]
    r2{"Safety rule: someone tries to delete<br/>the workspace?"}
    stop2["Blocked while consent records exist"]

    s1 --> s2
    s2 --> s3
    s3 --> s4
    s5 --> r1
    r1 -->|"yes"| stop1
    r1 -->|"no"| s6
    s6 --> s7
    s4 --> r2
    r2 -->|"yes"| stop2

    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class s2,s4,s6,s7 ours;
```

## Files in this pull request

**`backend/app/models/evidence.py`** (not a table)
- Why it exists: evidence must not disappear when a workspace is deleted, and Essa's workspace mixin always deletes along with the workspace. We could not edit his file, so we made our own.
- What is inside: `EvidenceOwnedMixin` (a `workspace_id` that blocks deletion, with RESTRICT), `CreatedAtMixin` (only a creation time, for rows that are never changed), `VerificationStatus` (unreviewed, ai_labeled, human_verified, rejected, excluded), and `values_sql()` which writes the SQL for "this column must be one of these values".
- What it connects to: used by the consent and (in later pull requests) all evidence tables.

**`backend/app/models/consent_record.py`** (table `consent_records`)
- Why it exists: to prove what a lead agreed to, per channel, and to never treat "not known" as "yes".
- What is inside: which lead, which channel (email, voice, recording), the answer (granted, denied, unknown, with unknown as the default), where we learned it, when, and a free-text note. Only a creation time, because rows are never updated.
- What it connects to: `leads` (`lead_id`) and `workspaces` (`workspace_id`).

**`backend/app/models/webhook_event.py`** (table `webhook_events`)
- Why it exists: providers (email, voice) call us back, sometimes twice. We store each call once.
- What is inside: provider name, the provider's own event id, the raw payload (never empty, at worst `{}`), a processing status (received, processed, failed, ignored), and when it was processed.
- What it connects to: `workspaces` (`workspace_id`, optional).

**`backend/tests/support.py`** and **`backend/tests/test_consent_webhook_models.py`**
- Why they exist: shared test helpers (a session that always rolls back, so no test leaves rows behind) and the tests for this pull request. `test_lead_models.py` was updated to use the same helpers.

**`backend/app/models/__init__.py`** (existing file, only our lines added) and **the migration** `4959dd48a63d` (follows `186e6134efd9`).

## Rules the database enforces

- Consent defaults to `unknown`. Test: `test_consent_defaults_to_unknown`.
- Only known channels and statuses are accepted. Tests: `test_consent_with_an_unknown_channel_is_rejected`, `test_consent_with_an_unknown_status_value_is_rejected`.
- A workspace with a consent record cannot be deleted. Test: `test_workspace_with_a_consent_record_cannot_be_deleted`.
- The same webhook (same provider and event id) cannot be stored twice. Test: `test_saving_the_same_webhook_twice_is_rejected`. The same id from a different provider is fine: `test_same_event_id_from_another_provider_is_allowed`.
- A webhook may have no workspace yet, and starts with a safe default status. Test: `test_webhook_workspace_is_optional_and_defaults_are_set`.
- `values_sql` writes the right check text. Test: `test_values_sql_builds_a_check_expression`.

## Questions Essa may ask

- "Never updated" is a rule for the code today. The database does not yet block `UPDATE` on `consent_records`. A trigger could be added later if we want a hard guarantee.
- `webhook_events.workspace_id` uses RESTRICT as well, so a workspace that received webhooks cannot be deleted either. Archiving is the plan.
