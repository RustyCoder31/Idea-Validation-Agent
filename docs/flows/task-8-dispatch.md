# Task 8 — Dispatch (sending approved messages)

This part of ProofLoop remembers **which approved messages we sent, to whom, and in which bundle**, so that nothing goes out twice and nothing is lost halfway.

## Like I am 10

Think of a post office. A founder fills a box with letters, but the post office only takes the box if it carries two stamps: one saying "a grown-up approved this plan" and one saying "this is the exact script we use". That box is a batch. Every letter in the box gets its own ticket with a unique number written on it. If the same ticket number shows up again, the post office says "we already did that one" and refuses. A person can also only have one letter per box. Last of all there is a small "to send" tray on the counter. Before the letter-carrier leaves, we put a note in the tray, so if the carrier trips on the way, the note is still there and nobody forgets the letter.

## Flowchart 1 — Who connects to whom

```mermaid
flowchart LR
    ws1["workspaces<br/>workspace.py"]
    run1["validation_runs<br/>validation_run.py"]
    play1["outreach_playbooks<br/>outreach_playbook.py"]
    appr1["approvals<br/>approval.py"]
    lead1["leads<br/>lead.py"]
    batch1["dispatch_batches<br/>dispatch_batch.py"]
    rec1["dispatch_records<br/>dispatch_record.py"]
    out1["outbox_events<br/>outbox_event.py"]

    batch1 -->|"workspace_id"| ws1
    batch1 -->|"validation_run_id"| run1
    batch1 -->|"outreach_playbook_id"| play1
    batch1 -->|"approval_id"| appr1
    rec1 -->|"workspace_id"| ws1
    rec1 -->|"dispatch_batch_id"| batch1
    rec1 -->|"lead_id"| lead1
    out1 -->|"workspace_id"| ws1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class ws1,run1,play1,appr1 essa;
    class lead1,batch1,rec1,out1 ours;
```

`outbox_events` points to other rows by id (`aggregate_type` and `aggregate_id`) without a database link, so it can announce any kind of change.

## Flowchart 2 — How a piece of data travels

```mermaid
flowchart TD
    s1["Step 1: Founder approves the playbook<br/>Essa's approvals row"]
    s2["Step 2: dispatch_batches gets a row<br/>it must name the approval and the playbook"]
    s3["Step 3: dispatch_records gets one row per lead<br/>each has a unique idempotency key"]
    s4["Step 4: outbox_events gets a note<br/>written in the same step"]
    r1{"Safety rule: idempotency key<br/>already used in this workspace?"}
    r2{"Safety rule: this lead already<br/>in this batch?"}
    stop1["Refused by the database<br/>no second message"]
    s5["Step 5: A worker reads the outbox note and sends"]
    s6["Step 6: dispatch_records is updated<br/>sent, provider reference, time or error"]
    s7["Step 7: A failed send is tried again later<br/>attempt_count goes up, available_at moves"]

    s1 --> s2
    s2 --> s3
    s3 --> r1
    r1 -->|"yes"| stop1
    r1 -->|"no"| r2
    r2 -->|"yes"| stop1
    r2 -->|"no"| s4
    s4 --> s5
    s5 --> s6
    s5 --> s7

    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class s2,s3,s4,s6,s7 ours;
```

## Files in this pull request

**`backend/app/models/dispatch_batch.py`** (table `dispatch_batches`)
- Why it exists: to group messages that go out together and tie them to the approval that allowed them.
- What is inside: the channel (email or voice), a status (draft, queued, sending, completed, failed, cancelled), and two required links: the playbook and the approval. A batch without either cannot be saved.
- What it connects to: `workspaces`, `validation_runs`, `outreach_playbooks`, `approvals`. The approval and playbook cannot be deleted while a batch still uses them.

**`backend/app/models/dispatch_record.py`** (table `dispatch_records`)
- Why it exists: one row for every message to one person, so we can track and retry each one.
- What is inside: the unique idempotency key, a status (pending, sending, sent, failed, skipped), the provider's reference, an optional error text and the time it was sent.
- What it connects to: `dispatch_batches`, `leads`, `workspaces`.

**`backend/app/models/outbox_event.py`** (table `outbox_events`)
- Why it exists: the "to send" tray, so an announcement is never lost between the database and the outside world.
- What is inside: what it is about (type and id), the event type, a payload (never empty, at worst `{}`), a status (pending, published, failed), how many attempts, when it may next be tried, and when it was published.
- What it connects to: `workspaces`.

**`backend/tests/test_dispatch_models.py`**, **`backend/tests/support.py`** (two more helpers) and **`backend/app/models/__init__.py`** (our lines only), and the migration `251e2f52e6ad` (follows `4959dd48a63d`).

## Rules the database enforces

- A batch without an approval is refused. Test: `test_batch_without_approval_is_rejected`.
- A batch without a playbook is refused. Test: `test_batch_without_playbook_is_rejected`.
- Only known channels are accepted. Test: `test_batch_with_unknown_channel_is_rejected`.
- An approval used by a batch cannot be deleted. Test: `test_approval_used_by_a_batch_cannot_be_deleted`.
- The same idempotency key twice in one workspace is refused. Test: `test_same_idempotency_key_in_same_workspace_is_rejected`.
- The same lead twice in one batch is refused. Test: `test_same_lead_twice_in_one_batch_is_rejected`.
- Sensible starting values. Tests: `test_batch_defaults_to_draft`, `test_record_defaults`, `test_outbox_event_defaults`.
- The attempt count can never be negative. Test: `test_outbox_negative_attempt_count_is_rejected`.

## Questions Essa may ask

- Whether the approval is really "approved", is for a playbook, and is for the same version is checked later in the service (Task 15), not in the database.
- Dispatch tables are operational data, not evidence, so they use the normal workspace link that deletes together with the workspace. The approval and playbook links deliberately have no cascade.
