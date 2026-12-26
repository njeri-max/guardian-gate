# Lesson 0: endpoints, and why we design first

## What you already built

An **API** lets one program ask another for something. In `app/main.py`:

```python
@app.get("/health")
def health_check():
    return {"status": "ok"}
```

- `GET` is the **method**: "please give me something".
- `/health` is the **path**: what is being asked for.
- The function is the **handler**: it prepares the answer.
- FastAPI turns the dictionary into **JSON** and sends it with status `200`, meaning success.

`/health` lets a hosting service check that the app is responding.

## What Milestone 0 adds

| Document | Question it answers |
|---|---|
| `docs/product-brief.md` | Who is this for, and why? |
| `docs/wireframes.html` | What will people see? |
| `docs/data-model.md` | What must we remember? |
| Threat list (kept private) | What could go wrong? |

## Explain it two ways

**In an interview:** "I separated authorisation from release. A valid pass opens a pickup in an awaiting-check state, and only staff can move it to confirmed. That keeps a person responsible for the safety decision."

**To a parent:** "The app tells the teacher who you allowed. The teacher still checks the person's face before your child leaves."

## Interview questions

1. **Why design before coding?** Changing a sentence costs less than changing a database. It also exposed that 12 animals could not be unique in a class of 25.
2. **Why is a pickup a state machine?** It lists the allowed steps, so a rejected pickup can never jump to released.
3. **Why store a hash of the pass?** If the database leaks, the stored values cannot be shown as passes.
4. **Why can the same person be a parent and a guardian?** Roles describe a relationship, not a type of human.
5. **What can the system not protect against?** Staff who confirm without looking. We can record and discourage it, but not prevent it.

## Your change: add `/version`

**Set up once**

```
cd ~/guardian-gate
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Make the change**

1. In `app/main.py`, find the `/health` block. It has a path, a function name and an answer.
2. At the bottom of the file, write a new block with the same shape.
3. Use the path `/version`, a function name you choose, and the answer `{"version": "0.1.0"}`.

**Check it**

1. Run `uvicorn app.main:app --reload`.
2. Open <http://127.0.0.1:8000/version>. You should see your answer.
3. Open <http://127.0.0.1:8000/docs>. Your endpoint should be listed.
4. Press `Ctrl+C` in the terminal to stop the app.

| If you see | Check |
|---|---|
| `{"detail":"Not Found"}` | Is the path spelled correctly, and is the file saved? |
| `IndentationError` | Is `return` indented by four spaces? |
| `command not found: uvicorn` | Did you run the `source` line in this terminal? |

## Teach-back

Rough sentences are fine. The aim is to find what is still unclear.

**1. What happens between opening `/health` and seeing the answer?**
Think of a waiter taking an order to the kitchen and returning with a plate.
*Start with:* "My browser asks for... FastAPI finds... then sends back..."

**2. Why does the buddy wake at "confirmed" and not at "scanned"?**
Think of a valid ticket in the wrong person's hand.
*Start with:* "A scan only proves... but a person still has to..."

**3. Which threat worries you most, and what remains after our defence?**
There is no right answer. Choose one from the private threat list.
*Start with:* "I worry about... We reduce it by... but what remains is..."

## Talk to a real user

Choose a teacher, daycare worker, school guard or parent. You can send:

> Hi! I'm designing a tool to make school pickup safer, and I'd love to learn how it really works. Could I ask you five short questions? It'll take about 10 minutes. I won't record your name or any child's details.

Ask the five questions in `docs/product-brief.md`. Listen more than you explain, and ask about what really happened last time.

This repo is public, so copy this table into `docs/private/` before filling it in. Even there, write roles and never names, schools or children's details.

| Role | What happens today | Hardest moment | What surprised me |
|---|---|---|---|
| | | | |
