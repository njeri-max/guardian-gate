# Lesson 3: a safe pickup

## The story in code

1. Mary opens her pass. `POST /api/passes` checks today's permission and makes a random code that lasts one minute.
2. Staff scan it. `POST /api/gate/scan` uses it up and opens a pickup that is **awaiting a check**.
3. Staff compare Mary's face and press **confirm** or **reject**.
4. The child is handed over, and staff press **release**. The parents are notified.

The rules are in `app/services/pickups.py`. Permission and blocks are checked again at every step forward, because they may change in between.

## Three big ideas

**State machine.** A pickup can only follow allowed steps. `NEXT` lists them. Release straight after a scan is impossible.

**Race condition.** Two gates scan one pass at the same moment. If the code asked "is it unused?" and then saved "used", both might hear "yes". Instead, one database update does both, and only one request can win.

**Sealed history.** Each event gets a seal made from its contents, the previous seal and a secret key. Change an old event and its seal no longer matches.

## Explain it two ways

**In an interview:** "Using a pass is one conditional update inside a transaction, tested with six simultaneous scans. Every decision for a school takes a short lock, which also keeps the history in order."

**To a parent:** "Each pass is like a cinema ticket. Once it is torn, nobody can use it again. And the teacher still looks at the person's face."

## Interview questions

1. **Why check again at confirm and release?** A parent may cancel, or an admin may add a block, after the scan.
2. **Does a dead phone skip the rules?** No. Staff can continue without a pass, but never without permission, and must write a reason.
3. **Why is a blocked person shown a vague message?** A clear one could start an argument at the gate. Staff and admins get the real alert.
4. **What can the sealed history not do?** Someone with both the database and the secret key could rebuild it. Missing events at the end only show if you kept an earlier seal.
5. **What is a weakness of blocks?** They compare names. Capitals, accents and spaces are handled, but a different spelling or a false name is not. The face check still matters.

## Teach-back

1. Why does the child's buddy wake at "confirmed" and not at "scanned"?
2. What would go wrong if checking and using a pass were two separate steps?
3. Why does the history store numbers instead of names?
