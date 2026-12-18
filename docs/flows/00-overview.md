# ProofLoop database â€” the big picture

This folder explains the database tables in plain English. Each task has its own page. This page shows everything built so far.

## Legend

- Grey boxes are tables built by Essa (Tasks 1, 5 and 6).
- Blue boxes are tables built by Arbaaz (Tasks 7 to 11).
- A solid arrow is a required link. A dashed arrow is an optional link (it may be empty).
- Every arrow is named after the column that holds the link.

## Chart A — Foundation and leads

```mermaid
flowchart LR
    ws1["workspaces"]
    proj1["projects"]
    run1["validation_runs"]
    cfg1["run_configurations"]
    plan1["validation_plans"]
    list1["lead_lists"]
    play1["outreach_playbooks"]
    appr1["approvals"]
    rep1["reports"]
    lead1["leads"]
    src1["lead_sources"]
    runlead1["run_leads"]

    proj1 -->|"workspace_id"| ws1
    run1 -->|"workspace_id"| ws1
    run1 -->|"project_id"| proj1
    cfg1 -->|"validation_run_id"| run1
    plan1 -->|"validation_run_id"| run1
    list1 -->|"validation_run_id"| run1
    play1 -->|"validation_run_id"| run1
    appr1 -->|"validation_run_id"| run1
    rep1 -->|"validation_run_id"| run1
    lead1 -->|"workspace_id"| ws1
    src1 -->|"lead_id"| lead1
    runlead1 -->|"lead_id"| lead1
    runlead1 -->|"validation_run_id"| run1
    runlead1 -.->|"lead_list_id"| list1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class ws1,proj1,run1,cfg1,plan1,list1,play1,appr1,rep1 essa;
    class lead1,src1,runlead1 ours;
```

Not drawn, to keep it readable: `users`, `workspace_members`, and the `workspace_id` link that every business table has.

## Chart B — Consent and webhooks (evidence layer, started in Task 11)

```mermaid
flowchart LR
    ws1["workspaces"]
    lead1["leads"]
    cons1["consent_records"]
    hook1["webhook_events"]

    lead1 -->|"workspace_id"| ws1
    cons1 -->|"workspace_id"| ws1
    cons1 -->|"lead_id"| lead1
    hook1 -.->|"workspace_id"| ws1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class ws1 essa;
    class lead1,cons1,hook1 ours;
```

Evidence tables block deleting the workspace (RESTRICT). Leads and run leads are working data and are removed together with the workspace.

## Chart C — Dispatch (Task 8)

```mermaid
flowchart LR
    run1["validation_runs"]
    play1["outreach_playbooks"]
    appr1["approvals"]
    lead1["leads"]
    batch1["dispatch_batches"]
    rec1["dispatch_records"]
    out1["outbox_events"]

    batch1 -->|"validation_run_id"| run1
    batch1 -->|"outreach_playbook_id"| play1
    batch1 -->|"approval_id"| appr1
    rec1 -->|"dispatch_batch_id"| batch1
    rec1 -->|"lead_id"| lead1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class run1,play1,appr1 essa;
    class lead1,batch1,rec1,out1 ours;
```

`outbox_events` stands alone: it points to other rows by id only. Every table here also has a `workspace_id`, not drawn.

## Chart D — Interactions (Task 9)

```mermaid
flowchart LR
    run1["validation_runs"]
    lead1["leads"]
    cons1["consent_records"]
    thr1["email_threads"]
    msg1["email_messages"]
    call1["voice_calls"]
    rec1["recordings"]
    int1["interactions"]

    thr1 -->|"validation_run_id"| run1
    thr1 -->|"lead_id"| lead1
    msg1 -->|"email_thread_id"| thr1
    call1 -->|"validation_run_id"| run1
    call1 -->|"lead_id"| lead1
    rec1 -->|"voice_call_id"| call1
    rec1 -->|"consent_record_id"| cons1
    int1 -->|"validation_run_id"| run1
    int1 -.->|"email_thread_id"| thr1
    int1 -.->|"voice_call_id"| call1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class run1 essa;
    class lead1,cons1,thr1,msg1,call1,rec1,int1 ours;
```

All of these are evidence tables: deleting the workspace, run or lead that they point to is blocked. `interactions` also points to `leads` (`lead_id`), not drawn twice.

## Chart E — Transcripts and learning (Task 10)

```mermaid
flowchart LR
    run1["validation_runs"]
    int1["interactions"]
    msg1["email_messages"]
    tr1["transcripts"]
    turn1["transcript_turns"]
    ann1["annotations"]
    sig1["customer_signals"]
    qi1["question_instances"]
    qe1["question_evaluations"]

    tr1 -->|"interaction_id"| int1
    turn1 -->|"transcript_id"| tr1
    ann1 -->|"transcript_turn_id"| turn1
    sig1 -->|"interaction_id"| int1
    sig1 -.->|"transcript_turn_id"| turn1
    sig1 -.->|"email_message_id"| msg1
    qi1 -->|"validation_run_id"| run1
    qi1 -.->|"interaction_id"| int1
    qe1 -->|"question_instance_id"| qi1

    classDef essa fill:#e5e7eb,stroke:#6b7280,color:#111;
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class run1 essa;
    class int1,msg1,tr1,turn1,ann1,sig1,qi1,qe1 ours;
```

Original words (`transcript_turns`) are never edited: comments and grades live in their own tables and start as `unreviewed` until a human checks them.

## Reading order

Start with the workspace (the customer account), then the project (one business idea), then the validation run (one attempt to test the idea). Essa's tables describe the plan, the lead list, the playbook, the approvals and the report for a run. Our tables describe the people involved: first the leads (Task 7, [task-7-leads.md](task-7-leads.md)). Then consent and webhooks (Task 11, [task-11-consent-webhooks.md](task-11-consent-webhooks.md)). Then sending ([task-8-dispatch.md](task-8-dispatch.md)). Then replies, calls and recordings ([task-9-interactions.md](task-9-interactions.md)). Finally, what was learned from them ([task-10-transcripts-signals.md](task-10-transcripts-signals.md)). Essa's `audit_log` and `workflow_event` tables are not drawn because they are not built yet.
