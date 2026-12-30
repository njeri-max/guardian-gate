# Data model

```mermaid
erDiagram
    SCHOOL ||--o{ MEMBERSHIP : has
    USER ||--o{ MEMBERSHIP : holds
    SCHOOL ||--o{ CLASSROOM : has
    CLASSROOM ||--o{ CHILD : contains
    CHILD ||--o{ CHILD_PARENT : has
    USER ||--o{ CHILD_PARENT : "is parent in"
    CHILD ||--o{ AUTHORISATION : "is covered by"
    USER ||--o{ AUTHORISATION : "is guardian in"
    CHILD ||--o{ BLOCK : "is protected by"
    AUTHORISATION ||--o{ PICKUP_PASS : issues
    CHILD ||--o{ PICKUP : has
    PICKUP_PASS o|--o| PICKUP : opens
    SCHOOL ||--o{ HISTORY_EVENT : records
    USER ||--o{ NOTIFICATION : receives
```

## Main tables

| Table | Important fields | Rule |
|---|---|---|
| `membership` | user, school, role | One person can hold several roles |
| `child` | classroom, name, animal, scarf | Animal and scarf pair is unique in a classroom |
| `authorisation` | child, guardian, date, status | Active or cancelled |
| `block` | child, adult's name, reason | Admin only; always wins |
| `pickup_pass` | token hash, expiry, used time | The raw token is never stored |
| `pickup` | child, adult, status, reason when there is no pass | One open or completed pickup per child per day |
| `history_event` | actor, action, ids, seal | Added to, never edited; contains no names |

Every school-owned table carries `school_id`, and every query filters by it.

**Why scarves?** Twelve animals cannot be unique in a class of 25. Twelve animals with four scarves give 48 buddies. Each scarf has a pattern as well as a colour, so it does not rely on colour vision.

## Life of a pickup

```mermaid
stateDiagram-v2
    [*] --> awaiting_check: valid pass scanned
    [*] --> awaiting_check: manual override started
    awaiting_check --> confirmed: staff match the person
    awaiting_check --> rejected: staff refuse
    confirmed --> released: child handed over
    confirmed --> cancelled: staff stop the pickup
    released --> [*]
    rejected --> [*]
    cancelled --> [*]
```

The pass is used up at the scan. The buddy wakes only at `confirmed`, after the human check. The parent is notified at `released`.

A rejected or cancelled pickup can be followed by a new attempt. An invalid scan creates an audit event, not a pickup.
