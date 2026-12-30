# guardian-gate
A child pickup safety API, built while learning APIs step by step

**Status:** working on your own computer, not yet hosted. A parent gives permission, the guardian shows a one-minute pass, staff check the face, and the child's animal buddy wakes up on the classroom screen. All people are made up. This is a prototype: do not use it with real families yet.

**Built with:** FastAPI, PostgreSQL, React, TypeScript, pytest, Playwright and GitHub Actions.

## Run it

You need Python 3.12 or newer, PostgreSQL 16 and Node 22 or newer.

```
make setup   # once
make dev     # starts the database, adds made-up data, runs the app
make check   # tests and code checks
make e2e     # plays a whole pickup in Chrome
make stop    # stops the database
make reset   # deletes the local demo data and starts fresh
```

Then open <http://127.0.0.1:8000> and log in as one of these made-up people. The API guide is at `/docs`. The password is `sleepy-elephant-demo`.

| Email | Role |
|---|---|
| `admin@example.com` | School admin |
| `gate@example.com` | Gate staff |
| `parent@example.com` | Parent |
| `guardian@example.com` | Guardian |

## Design

- [Product brief](docs/product-brief.md): who it is for, and the safety rules
- [Data model](docs/data-model.md): what it stores, and the life of a pickup
- [Art direction](docs/art-direction.md): the paper-puppet style
- [Wireframes](docs/wireframes.html) and [classroom animation](docs/classroom-animation.html): download and open in a browser
- Lessons as I build: [0, endpoints](notes/lesson-00.md), [1, saving data](notes/lesson-01.md), [2, login and roles](notes/lesson-02.md), [3, safe pickups](notes/lesson-03.md) and [4, screens and the pipeline](notes/lesson-04.md)
