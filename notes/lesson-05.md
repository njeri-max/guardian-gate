# Lesson 5: going online

## CI and CD

- **CI**, continuous integration: GitHub checks every change on a clean computer.
- **CD**, continuous deployment: when every check is green on `main`, the new version goes online by itself.

```
you push → GitHub runs the checks → you merge → checks run on main → Render puts it online
```

If one check fails, Render keeps the old version running. That rule is one line in `render.yaml`: `autoDeployTrigger: checksPass`.

**A real example.** Our first four pull requests failed on GitHub while every test passed on the Mac. The Mac ran `python -m pytest`; GitHub ran `pytest`, which could not find our `app` folder. One line in `pyproject.toml` fixed it. Finding "it only works on my computer" problems is the reason CI exists.

## The parts

| Part | Job |
|---|---|
| `Dockerfile` | A recipe that packs the pages and the API into one box that runs the same anywhere |
| Render | Runs the box and gives it a secure https address |
| Neon | Keeps the PostgreSQL database |
| `render.yaml` | Tells Render the settings. It names the secrets but never contains them |

The `package` job in the pipeline builds the box and starts it, so a broken one never goes online.

## Secrets

- `DATABASE_URL` is the address **and password** of the database. It is pasted into Render only.
- `HISTORY_KEY` seals the history. Render invents it. The app refuses to start online with the public practice key.

## A pretend school for each visitor

If all visitors shared one school, they would release each other's children and read each other's typing. So each visitor gets a private one, opened by a long random key. It is deleted after a day: the clean-up runs when the app starts and when someone opens a new demo.

The history normally cannot be deleted. The database makes one exception: a pretend school's history, when the whole school goes.

## Honest limits

- The free host sleeps when nobody visits, so the first visit can take about a minute.
- This is a showcase. Real families would need a privacy review, email delivery, password reset and a second login step first.

## Try it

1. Run `make dev`, open <http://127.0.0.1:8000> and press **Try it with a pretend school**.
2. Open the **Classroom** link and put the two windows side by side.
3. Become the aunt, take the pass to the gate, and wake the elephant.
4. In the office, block Mary Otieno for Leo. Allow her to collect Leo, then try. What stops her?
