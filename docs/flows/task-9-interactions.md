# Task 9 — Interactions (emails, calls and recordings)

This part of ProofLoop keeps **the original emails and phone calls with each person**, plus one "hub" entry per conversation, so everything about a person is in one place and nothing is ever lost.

## Like I am 10

Imagine a filing cabinet for each person we talk to. An email conversation goes in a folder (the thread), and every single email in it is a page that we never erase or rewrite. A phone call gets its own card. If the call was recorded, we do not put the tape in the cabinet because it is too big. We put a note on the card saying which shelf in the warehouse holds the tape, and we clip to it the permission slip that says we were allowed to record. At the front of the cabinet there is an index card, the "interaction", which says "this conversation was an email, folder number 7" or "this conversation was a call, card number 3". An index card must point to exactly one folder or one call card, never both and never none. And nobody may throw the cabinet away while it still has papers in it.

## Flowchart 1 — Who connects to whom

```mermaid
flowchart LR
    ws1["workspaces<br/>workspace.py"]
    run1["validation_runs<br/>validation_run.py"]
    lead1["leads<br/>lead.py"]
    cons1["consent_records<br/>consent_record.py"]
    thr1["email_threads<br/>email_thread.py"]
    msg1["email_messages<br/>email_message.py"]
    call1["voice_calls<br/>voice_call.py"]
    rec1["recordings<br/>recording.py"]
    int1["interactions<br/>interaction.py"]

    thr1 -->|"validation_run_id"| run1
    thr1 -->|"lead_id"| lead1
    msg1 -->|"email_thread_id"| thr1
    call1 -->|"validation_run_id"| run1
    call1 -->|"lead_id"| lead1
    rec1 -->|"voice_call_id"| call1
    rec1 -->|"consent_record_id"| cons1
    int1 -->|"validation_run_id"| run1
    int1 -->|"lead_id"| lead1
    int1 -.->|"email_thread_id"| thr1
    int1 -.->|"voice_call_id"| call1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class ws1,run1 essa;
    class lead1,cons1,thr1,msg1,call1,rec1,int1 ours;
```

Dashed arrows are optional, but the interaction needs exactly one of the two. Every table here also has a `workspace_id` pointing to `workspaces`; it is not drawn to keep the chart readable.

## Flowchart 2 — How a piece of data travels

```mermaid
flowchart TD
    s1["Step 1: Approved email is sent<br/>see Task 8"]
    s2["Step 2: email_threads gets a row<br/>for this lead and this run"]
    s3["Step 3: email_messages gets the outbound email<br/>and later each reply, never edited"]
    s4["Step 4: interactions gets ONE hub row<br/>type email, points to the thread"]
    s5["Step 5: A call is made<br/>voice_calls gets a row"]
    s6["Step 6: interactions gets ONE hub row<br/>type voice, points to the call"]
    r1{"Safety rule: was recording<br/>permission recorded?"}
    s7["Step 7: recordings gets a pointer to the audio<br/>storage key only, never the audio"]
    stop1["No consent record, no recording row"]
    r2{"Safety rule: same provider message id<br/>already in this thread?"}
    stop2["Duplicate refused by the database"]
    r3{"Safety rule: someone tries to delete<br/>the workspace?"}
    stop3["Blocked while evidence exists"]

    s1 --> s2
    s2 --> s3
    s3 --> r2
    r2 -->|"yes"| stop2
    r2 -->|"no"| s4
    s5 --> s6
    s5 --> r1
    r1 -->|"no"| stop1
    r1 -->|"yes"| s7
    s4 --> r3
    r3 -->|"yes"| stop3

    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class s2,s3,s4,s5,s6,s7 ours;
```

## Files in this pull request

All five tables are evidence: they use the workspace link that blocks deletion (RESTRICT), and their links to runs, leads and each other also block deletion.

**`backend/app/models/email_thread.py`** (table `email_threads`)
- Why it exists: to group the emails of one conversation.
- What is inside: subject, the provider's thread id (optional, but unique per workspace when present), a creation time.
- What it connects to: `validation_runs`, `leads`, `workspaces`. `email_messages` and `interactions` point to it.

**`backend/app/models/email_message.py`** (table `email_messages`)
- Why it exists: the original text of each email, which must never change.
- What is inside: direction (outbound or inbound), the provider's message id, sender, recipient, body text, sent time.
- What it connects to: `email_threads` (`email_thread_id`), `workspaces`.

**`backend/app/models/voice_call.py`** (table `voice_calls`)
- Why it exists: the facts of one phone call.
- What is inside: provider call id (unique per workspace when present), a status (queued, ringing, in_progress, completed, no_answer, failed), start time, duration in seconds (never negative). The 150 or 300 second limit is in Essa's run configuration, not here.
- What it connects to: `validation_runs`, `leads`, `workspaces`.

**`backend/app/models/recording.py`** (table `recordings`)
- Why it exists: to find the audio without storing it in the database.
- What is inside: the storage key, the content type, the size in bytes. No audio bytes at all.
- What it connects to: `voice_calls`, `consent_records` (the permission to record, required), `workspaces`.

**`backend/app/models/interaction.py`** (table `interactions`)
- Why it exists: one place to list every conversation with a person, whatever the channel.
- What is inside: the type (email or voice), the thread or the call, and when it happened. A check named `channel_record_matches_type` makes sure that exactly one of the two links is set and that it matches the type. A thread or a call can have only one interaction.
- What it connects to: `validation_runs`, `leads`, `email_threads`, `voice_calls`, `workspaces`.

**`backend/tests/test_interaction_models.py`**, **`backend/tests/support.py`** (more helpers), **`backend/app/models/__init__.py`** (our lines only), and the migration `fc71eecb0359` (follows `251e2f52e6ad`).

## Rules the database enforces

- An interaction with both ids, neither id, or the wrong id for its type is refused. Tests: `test_interaction_with_both_ids_is_rejected`, `test_interaction_with_neither_id_is_rejected`, `test_interaction_with_the_wrong_id_for_its_type_is_rejected`, `test_interaction_with_an_unknown_type_is_rejected` (good cases: `test_email_interaction_with_a_thread_is_accepted`, `test_voice_interaction_with_a_call_is_accepted`).
- One thread cannot have two interactions. Test: `test_one_thread_cannot_have_two_interactions`.
- A workspace holding an interaction cannot be deleted. Test: `test_workspace_holding_an_interaction_cannot_be_deleted`.
- The same provider message id twice in one thread is refused, but it is fine in another thread. Tests: `test_duplicate_provider_message_id_in_same_thread_is_rejected`, `test_same_provider_message_id_in_another_thread_is_allowed`.
- Only known email directions. Test: `test_email_message_with_unknown_direction_is_rejected`.
- The same provider thread id twice in one workspace is refused. Test: `test_duplicate_provider_thread_id_in_same_workspace_is_rejected`.
- Call defaults, duplicate provider call id and negative duration are refused. Tests: `test_voice_call_defaults_and_duplicate_provider_call_id`, `test_negative_call_duration_is_rejected`.
- A recording needs a consent record and stores no audio. Test: `test_recording_is_a_pointer_and_needs_a_consent_record`. A consent record used by a recording cannot be deleted: `test_consent_record_used_by_a_recording_cannot_be_deleted`.

## Questions Essa may ask

- The unique rules on provider thread id, provider call id and "one interaction per thread or call" are not in the task brief. We added them so a repeated webhook cannot create doubles. They can be removed if you prefer.
- `recordings.consent_record_id` is required, so a recording row cannot exist without a consent record, even a `denied` or `unknown` one. Whether consent is actually `granted` is checked in the service (Task 16).
