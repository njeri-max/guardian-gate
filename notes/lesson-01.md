# Lesson 1: sending data and keeping it

`GET` asks for something. `POST` **sends** something, such as a new child's details.

## Follow one request

1. You send JSON to `POST /api/children`.
2. `ChildCreate` in `app/schemas.py` checks it, like a receptionist checking a form. If the form is wrong, the answer is `422` and our function never runs.
3. `add_child` in `app/routers/children.py` checks that the classroom belongs to this school.
4. **PostgreSQL**, our database, saves the child. It also enforces the rule that no two children in a classroom share a buddy.
5. The answer is `201`, with the child's new `id`.

| Code | Meaning | Example |
|---|---|---|
| `201` | Created | Amina was added |
| `404` | Not found | That classroom is not in this school |
| `409` | Clashes with something we have | That buddy is taken |
| `422` | The form is wrong | No name, or a "dragon" |

## Words worth knowing

- **Table:** like a spreadsheet tab. Ours include children, classrooms and authorisations.
- **Relationship:** a child row stores a `classroom_id`, which points to a classroom row.
- **Constraint:** a rule the database never lets anyone break.
- **Migration:** a saved, repeatable step that changes the tables. Ours are in `migrations/`.

## Try it

Run `make dev`, open <http://127.0.0.1:8000/docs>, log in with **POST /api/login** as `admin@example.com` (password in the README), then use **POST /api/children** with **Try it out**:

1. Send this and expect `201`:

```json
{"name": "Baraka", "classroom_id": 1, "animal": "zebra", "scarf": "checks"}
```

2. Change only the name and expect `409`.
3. Change the animal to `dragon` and expect `422`.
4. Stop the app, start it again and run **GET /api/children**. Baraka is still there.

## Explain it two ways

**In an interview:** "Pydantic validates the shape of a request. The database enforces uniqueness, because if my code checked first and saved second, two simultaneous requests could both pass the check. A test sends eight at once and proves that only one wins."

**To a parent:** "You choose who may collect your child, and on which day. If you change your mind, you cancel it, and the school can still see what was changed."

## Interview questions

1. **GET or POST?** GET reads and should change nothing. POST sends data, often to create something.
2. **Why let the database enforce the buddy rule?** It is the one place every request passes through, so timing cannot get around it.
3. **Why `404` for another school's child?** Saying "forbidden" would confirm that the child exists.
4. **Why cancel a permission instead of deleting it?** The school may need to explain what happened later.
5. **Why does "today" need a time zone?** At 1:30 AM in Nairobi it is still yesterday in London, where a server might be.

## Teach-back

1. Why is Baraka still there after a restart?
2. Why did the copy get `409`, but the dragon get `422`?
3. What could go wrong if the app, not the database, checked for a taken buddy?
