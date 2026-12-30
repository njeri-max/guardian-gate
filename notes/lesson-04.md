# Lesson 4: screens, live updates and a pipeline

## Three programs working together

1. **The browser** runs our React pages from `web/src/`. It draws screens and asks the API for data.
2. **The API** in `app/` makes every safety decision. The pages are only a friendly face for it.
3. **The database** remembers.

## How the elephant knows when to wake

The classroom page opens one long connection to `/api/screen/live` and listens. This is called **Server-Sent Events**. When staff press confirm, the server sends a new list:

```json
[{"animal": "elephant", "scarf": "stripes", "awake": true}]
```

There is no name in it. The screen cannot leak what it never receives.

## What the pipeline does

**CI** means continuous integration: every change is checked before it joins `main`. Our file is `.github/workflows/ci.yml`.

| Job | What it does |
|---|---|
| `quality` | Looks for mistakes, risky code and unsafe packages |
| `tests` | Starts a fresh database and runs the server tests |
| `browser` | Opens real browsers and plays a whole pickup |

All three run at the same time on GitHub's computers. A green tick means every step passed. A red cross means open it and read the failing step.

**CD** means continuous delivery: publishing the app after the checks pass. That needs a host, so it comes next.

## Explain it two ways

**In an interview:** "A browser test logs in as an admin, a guardian, a staff member and a parent at once. It checks that a scan alone wakes nobody, and that the buddy wakes only after the human check."

**To a parent:** "Your child sees their animal wake up when you arrive. Other people in the room see an elephant, not your child's name."

## Interview questions

1. **Why Server-Sent Events and not WebSockets?** The screen only listens, so the simpler tool is enough.
2. **Why check everything again on the server?** Anyone can change or skip a web page.
3. **Why is the pass replaced after 50 seconds when it lasts 60?** So the code on the phone never expires while staff are scanning it.
4. **What if the internet fails?** The page says so and asks staff to use the school's usual process.
5. **What is not proven yet?** Scanning with a real phone camera in poor light, and the Kiswahili wording, which a fluent speaker must check.

## Teach-back

1. What is the difference between CI and CD?
2. Why does the classroom screen receive no names, instead of hiding them?
3. Which job would fail if someone broke the confirm button?
