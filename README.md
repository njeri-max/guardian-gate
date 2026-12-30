# guardian-gate
A child pickup safety app, built while learning step by step.

[![CI](https://github.com/njeri-max/guardian-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/njeri-max/guardian-gate/actions/workflows/ci.yml)

[![A preview of the film: a parent allows an aunt to collect a child, staff check the aunt at the gate, and an elephant puppet wakes up in the classroom](docs/video/preview.gif)](https://njeri-max.github.io/guardian-gate/)

**[▶ Watch the two-minute film](https://njeri-max.github.io/guardian-gate/)** (no sound needed) or [read it as text](docs/video/README.md).

**Try it: <https://guardian-gate.onrender.com>** Press **Try it with a pretend school**; no account needed. The free host sleeps when quiet, so the first visit can take about a minute.

**Status:** live as a demo. A parent gives permission, the guardian shows a one-minute pass, staff check the face, and the child's animal buddy wakes up on the classroom screen. All people are made up. This is a prototype: do not use it with real families yet.

**Built with:** FastAPI, PostgreSQL, React, TypeScript, pytest, Playwright, Docker and GitHub Actions.

## Run it

You need Python 3.12 or newer, PostgreSQL 16 or newer and Node 22 or newer.

```
make setup   # once
make dev     # starts the database, adds made-up data, runs the app
make check   # tests and code checks
make e2e     # plays a whole pickup in Chrome
make live    # plays the visitor stories on the real site
make stop    # stops the database
make reset   # deletes the local demo data and starts fresh
```

Then open <http://127.0.0.1:8000> and press **Try it with a pretend school** to play every role. Or log in as one of these made-up people. The API guide is at `/docs`. The password is `sleepy-elephant-demo`.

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
- [Wireframes](https://njeri-max.github.io/guardian-gate/wireframes.html) and [classroom animation](https://njeri-max.github.io/guardian-gate/classroom-animation.html)
- Lessons as I build: [0, endpoints](notes/lesson-00.md), [1, saving data](notes/lesson-01.md), [2, login and roles](notes/lesson-02.md), [3, safe pickups](notes/lesson-03.md), [4, screens and the pipeline](notes/lesson-04.md) and [5, going online](notes/lesson-05.md)
