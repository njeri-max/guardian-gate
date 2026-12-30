# Lesson 2: who are you, and what may you do?

- **Authentication** asks "who are you?" That is logging in. Failing gives `401`.
- **Authorisation** asks "may you do this?" That is roles. Failing gives `403`.

## What happens when you log in

1. `POST /api/login` compares your password with a stored **hash**, a scrambled form that cannot be turned back.
2. The server makes a long random token and sends it as a **cookie**. Page scripts cannot read it.
3. The database keeps only a fingerprint of that token.
4. Every later request brings the cookie, and `logged_in` in `app/security.py` finds you and your roles.

## Who can do what

| | Admin | Gate staff | Parent | Guardian |
|---|---|---|---|---|
| Add classrooms, children, people | ✓ | | | |
| See children | All | All | Their own | |
| Add a trusted adult | ✓ | | Their own children | |
| Allow or cancel a pickup | ✓ | | Their own children | |
| See permissions | All | All | Their own children | Their own |

One test tries **every** endpoint as **every** role. Another fails if someone adds an endpoint and forgets to include it in that table.

## Explain it two ways

**In an interview:** "Sessions are random tokens in HttpOnly cookies, stored as hashes and checked on the server, so logging out or losing a role works immediately. Every query is limited to the caller's school and, for parents, their own children."

**To a parent:** "Only you and the school can choose who collects your child. Another parent cannot even see your child's name."

## Interview questions

1. **Why hash passwords?** If the database leaks, nobody can read them. Argon2 is also deliberately slow to guess.
2. **Why give the same answer for a wrong password and an unknown email?** Otherwise an attacker could learn who has an account.
3. **Why lock after five wrong tries?** It stops fast guessing. The lock ends after 15 minutes, because attackers could also use it to annoy someone.
4. **Why invitations instead of open sign-up?** The school decides who belongs. Each code works once and expires after seven days.
5. **What is still missing?** Email delivery, password reset and a second login step. A real pilot needs all three.

## Teach-back

1. What is the difference between `401` and `403`?
2. Why does the database store a fingerprint of the cookie, and not the cookie?
3. A guardian logs in and sees no children. Why is that right?
