# guardian-gate
A child pickup safety API, built while learning APIs step by step

**Status:** early prototype. the API saves classrooms, children, guardians and one-day pickup permissions. There is no login yet, so run it only on your own computer with made-up people. Passes and the release flow are designed but not built. All people shown are made up.

## Run it

You need Python 3.12 or newer and PostgreSQL 16.

```
make setup   # once
make dev     # starts the database, adds made-up data, runs the app
make check   # tests and code checks
make stop    # stops the database
```

Then open <http://127.0.0.1:8000/docs>.

## Design

- [Product brief](docs/product-brief.md): who it is for, and the safety rules
- [Data model](docs/data-model.md): what it stores, and the life of a pickup
- [Art direction](docs/art-direction.md): the paper-puppet style
- [Wireframes](docs/wireframes.html) and [classroom animation](docs/classroom-animation.html): download and open in a browser
- Lessons as I build: [0, endpoints](notes/lesson-00.md) and [1, saving data](notes/lesson-01.md)
