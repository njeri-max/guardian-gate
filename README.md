# guardian-gate
**Every child goes home with the right person.** GuardianGate is a school pickup safety app: parents choose who may collect, staff check the person at the gate, and an animal buddy wakes up to tell the child their grown-up is here.

[![CI](https://github.com/njeri-max/guardian-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/njeri-max/guardian-gate/actions/workflows/ci.yml)

[![A preview of the film: a parent allows an aunt to collect a child, staff check the aunt at the gate, and an elephant puppet wakes up in the classroom](docs/video/preview.gif)](https://njeri-max.github.io/guardian-gate/)

**[▶ Watch the two-minute film](https://njeri-max.github.io/guardian-gate/)** (no sound needed) or [read it as text](docs/video/README.md).

**Try it: <https://guardian-gate.onrender.com>** Press **Try it with a pretend school**; no account needed. On a phone, choose **Add to Home Screen** in the browser menu to keep it like an app. The free host sleeps when quiet, so the first visit can take about a minute.

**Status:** live as a demo. A parent gives permission, the guardian shows a one-minute pass, staff check the face, and the child's animal buddy wakes up on the classroom screen. All people are made up. This is a prototype: do not use it with real families yet.

**Keeping children safe:** [How we protect children](https://guardian-gate.onrender.com/protect) compares the app with guidance from UNICEF, Kenya's data protection office and the NSPCC, and says what is not done yet.

**Owl, the helper:** a parent can type "Grandma is collecting Amina on Friday" and Owl fills in the form. Owl uses simple rules today, not AI. It cannot allow, release or block anyone, and it must pass [an exam](tests/test_owl.py) of tricky sentences before every release.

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
