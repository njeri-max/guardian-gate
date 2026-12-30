# guardian-gate
A child pickup safety API, built while learning APIs step by step

**Status:** in progress. The API handles the whole pickup: permission, a one-minute single-use pass, a human face check, release, alerts and a tamper-evident history. The screens come next. All people are made up.

## Run it

You need Python 3.12 or newer and PostgreSQL 16.

```
make setup   # once
make dev     # starts the database, adds made-up data, runs the app
make check   # tests and code checks
make stop    # stops the database
make reset   # deletes the local demo data and starts fresh
```

Then open <http://127.0.0.1:8000/docs> and use **POST /api/login** with one of these made-up people. The password is `sleepy-elephant-demo`.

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
- Lessons as I build: [0, endpoints](notes/lesson-00.md), [1, saving data](notes/lesson-01.md), [2, login and roles](notes/lesson-02.md) and [3, safe pickups](notes/lesson-03.md)
