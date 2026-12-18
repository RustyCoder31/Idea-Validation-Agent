# Task 10 — Transcripts, signals and question grades

This part of ProofLoop turns a conversation into **the exact words spoken**, **small findings with proof**, and **a grade for each question we asked**, while keeping the original words untouched.

## Like I am 10

Picture a court reporter. She types down exactly what each person said, line by line, with the time. Those lines are sacred: nobody may change them. If a teacher wants to add a comment such as "this is where the customer got excited", she writes it on a sticky note and sticks it next to the line. Sticky notes written by a computer are marked "not checked yet" until a person looks at them. A finding, for example "this person said they would pay", must always point to the exact line (or the exact email) where it was said, so nobody can invent a finding out of thin air. Last of all there is a report card for each question we asked, saying how well it worked. The report card is also marked "not checked yet" until a human confirms it. And as with all our evidence, the whole book cannot be thrown away while it has pages in it.

## Flowchart 1 — Who connects to whom

```mermaid
flowchart LR
    run1["validation_runs<br/>validation_run.py"]
    int1["interactions<br/>interaction.py"]
    msg1["email_messages<br/>email_message.py"]
    tr1["transcripts<br/>transcript.py"]
    turn1["transcript_turns<br/>transcript_turn.py"]
    ann1["annotations<br/>annotation.py"]
    sig1["customer_signals<br/>customer_signal.py"]
    qi1["question_instances<br/>question_instance.py"]
    qe1["question_evaluations<br/>question_evaluation.py"]

    tr1 -->|"interaction_id"| int1
    turn1 -->|"transcript_id"| tr1
    ann1 -->|"transcript_turn_id"| turn1
    sig1 -->|"interaction_id"| int1
    sig1 -->|"validation_run_id"| run1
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

Dashed arrows are optional links, but a signal needs at least one of `transcript_turn_id` and `email_message_id`. `customer_signals` also points to `leads` (`lead_id`). Every table also has a `workspace_id`; neither is drawn, to keep the chart readable.

## Flowchart 2 — How a piece of data travels

```mermaid
flowchart TD
    s1["Step 1: A call or email thread exists<br/>interactions row from Task 9"]
    s2["Step 2: transcripts gets a row<br/>source human or machine, status unreviewed"]
    s3["Step 3: transcript_turns gets one row per spoken line<br/>never edited"]
    r1{"Safety rule: same turn number<br/>twice in one transcript?"}
    stop1["Refused by the database"]
    s4["Step 4: annotations gets notes beside the lines<br/>AI notes start as unreviewed"]
    s5["Step 5: customer_signals gets a finding"]
    r2{"Safety rule: does it point to a turn<br/>or an email message?"}
    stop2["No source, refused"]
    s6["Step 6: question_instances records each question asked"]
    s7["Step 7: question_evaluations grades it<br/>score 0 to 1, status unreviewed until a human checks"]
    r3{"Safety rule: someone tries to delete<br/>the workspace?"}
    stop3["Blocked while evidence exists"]

    s1 --> s2
    s2 --> s3
    s3 --> r1
    r1 -->|"yes"| stop1
    r1 -->|"no"| s4
    s4 --> s5
    s5 --> r2
    r2 -->|"no"| stop2
    r2 -->|"yes"| s6
    s6 --> s7
    s7 --> r3
    r3 -->|"yes"| stop3

    classDef ours fill:#dbeafe,stroke:#2563eb,color:#111;
    class s2,s3,s4,s5,s6,s7 ours;
```

## Files in this pull request

All six tables are evidence and use the workspace link that blocks deletion (RESTRICT). All their links to other rows block deletion too.

**`backend/app/models/transcript.py`** (table `transcripts`)
- Why it exists: the written version of one call or conversation.
- What is inside: language, source (human or machine), a verification status (starts `unreviewed`), a creation time.
- What it connects to: `interactions` (`interaction_id`), `workspaces`. `transcript_turns` point to it.

**`backend/app/models/transcript_turn.py`** (table `transcript_turns`)
- Why it exists: the exact words of each line, as immutable proof.
- What is inside: the turn number, the speaker, the text, start and end offsets in milliseconds (the end can never come before the start).
- What it connects to: `transcripts` (`transcript_id`), `workspaces`. `annotations` and `customer_signals` point to it.

**`backend/app/models/annotation.py`** (table `annotations`)
- Why it exists: to comment on a line without touching it.
- What is inside: author type (human or ai), a label, an optional note, a verification status (starts `unreviewed`).
- What it connects to: `transcript_turns` (`transcript_turn_id`), `workspaces`.

**`backend/app/models/customer_signal.py`** (table `customer_signals`)
- Why it exists: small findings such as pain, willingness to pay or objections, each tied to proof.
- What is inside: signal type, strength (weak, moderate, strong), the quote, a verification status (starts `unreviewed`), and a check named `source_required`.
- What it connects to: `validation_runs`, `leads`, `interactions`, `transcript_turns` (optional), `email_messages` (optional), `workspaces`.

**`backend/app/models/question_instance.py`** (table `question_instances`)
- Why it exists: to track each question actually asked, so questions can be compared across runs.
- What is inside: a question key, the exact text, when it was asked.
- What it connects to: `validation_runs`, `interactions` (optional), `workspaces`.

**`backend/app/models/question_evaluation.py`** (table `question_evaluations`)
- Why it exists: the grade of how a question went, kept apart from the question.
- What is inside: outcome (answered, partially_answered, deflected, declined, no_response), a score from 0 to 1, a rationale, who graded (human or ai), a verification status (starts `unreviewed`).
- What it connects to: `question_instances` (`question_instance_id`), `workspaces`.

**`backend/tests/test_transcript_models.py`**, **`backend/tests/support.py`** (more helpers), **`backend/app/models/__init__.py`** (our lines only), and the migration `5b3935b18612` (follows `fc71eecb0359`).

## Rules the database enforces

- A signal without a turn or an email message is refused. Tests: `test_signal_without_a_turn_or_an_email_message_is_rejected` (good cases: `test_signal_pointing_to_a_turn_is_accepted`, `test_signal_pointing_to_an_email_message_is_accepted`).
- The same turn number twice in one transcript is refused (fine in another transcript). Tests: `test_same_turn_index_twice_in_one_transcript_is_rejected`, `test_same_turn_index_in_another_transcript_is_allowed`.
- A turn cannot end before it starts. Test: `test_turn_that_ends_before_it_starts_is_rejected`.
- AI annotations and everything AI-made start as `unreviewed`. Tests: `test_ai_annotation_defaults_to_an_unverified_status`, `test_transcript_defaults_to_unreviewed`, `test_question_instance_and_evaluation_defaults`.
- Only known values: `test_transcript_with_unknown_source_is_rejected`, `test_annotation_with_unknown_author_type_is_rejected`, `test_signal_with_unknown_strength_is_rejected`.
- A question score above 1 is refused. Test: `test_question_evaluation_score_above_one_is_rejected`.
- A workspace holding a transcript cannot be deleted. Test: `test_workspace_holding_a_transcript_cannot_be_deleted`.

## Questions Essa may ask

- The brief did not say what an "unverified" status is called. We reuse the PRD's list (`unreviewed`, `ai_labeled`, `human_verified`, `rejected`, `excluded`) and default to `unreviewed`.
- The PRD also asks for transcription provider, model version and confidence. They are not in the task brief, so they are not here yet. They can be added in a small follow-up.
- `signal_type` is free text (for example `pain_point`, `willingness_to_pay`, `objection`) so the list can grow without a migration. Allowed values would be checked in the service.
