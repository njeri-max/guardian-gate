import { useState } from "react";
import { post, type Child, type Note, type Person, type Pickup } from "./api";
import { animals, Buddy, scarfNames } from "./Buddy";
import { Field, Form, PrivateLink, Problem, useAction, useLoad } from "./ui";

type Classroom = { id: number; name: string };
type Block = { id: number; child_id: number; name: string; reason: string; lifted_at: string | null };
type Check = { intact: boolean; events: number; first_problem: number | null };
const alerts: Record<string, string> = {
  blocked: "A blocked adult was stopped while collecting",
  used_pass: "A pass was used twice for",
  rejected: "Staff turned away an adult collecting",
};
const Choose = ({ label, name, options }: { label: string; name: string; options: { id: number | string; name: string }[] }) => (
  <label>
    {label}
    <select name={name} required>
      {options.map((option) => (
        <option key={option.id} value={option.id}>
          {option.name}
        </option>
      ))}
    </select>
  </label>
);
const plain = (words: string[]) => words.map((word) => ({ id: word, name: word }));

export function Admin() {
  const classrooms = useLoad<Classroom[]>("/classrooms");
  const children = useLoad<Child[]>("/children");
  const blocks = useLoad<Block[]>("/blocks");
  const pickups = useLoad<Pickup[]>("/pickups", 10);
  const notes = useLoad<Note[]>("/notifications", 10);
  const history = useLoad<Check>("/history/check", 30);
  const [link, setLink] = useState<{ note: string; link: string }>();
  const [role, setRole] = useState("parent");
  const { error, run } = useAction();
  const nameOf = (id: number) => children.data?.find((child) => child.id === id)?.name ?? "";
  const kids = children.data ?? [];
  const rooms = classrooms.data ?? [];

  return (
    <>
      <Problem>{error?.message ?? children.error}</Problem>
      {link && <PrivateLink key={link.link} {...link} copy="Copy link" copied="Copied" />}
      <section className="card">
        <h2>Today's pickups</h2>
        {notes.data
          ?.filter((note) => note.kind in alerts)
          .slice(0, 5)
          .map((note) => (
            <p key={note.id} className="problem">
              ✋ {alerts[note.kind]} {note.child.name} · {new Date(note.at).toLocaleString()}
            </p>
          ))}
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Child</th>
                <th>Adult</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {pickups.data?.map((pickup) => (
                <tr key={pickup.id}>
                  <td>{new Date(pickup.updated_at).toLocaleTimeString([], { timeStyle: "short" })}</td>
                  <td>{pickup.child.name}</td>
                  <td>{pickup.adult.name}</td>
                  <td>
                    {pickup.status.replace("_", " ")}
                    {pickup.without_pass_reason && ` · no pass: ${pickup.without_pass_reason}`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {pickups.data?.length === 0 && <p>No pickups yet today.</p>}
        {history.data && (
          <p className={history.data.intact ? "good" : "problem"}>
            {history.data.intact
              ? `🔒 History is intact: ${history.data.events} events checked.`
              : `✋ History was changed at event ${history.data.first_problem}.`}
          </p>
        )}
      </section>
      <section className="card">
        <h2>Classrooms</h2>
        <ul className="rows">
          {rooms.map((room) => (
            <li key={room.id}>
              <strong className="grow">{room.name}</strong>
              <button
                className="quiet"
                onClick={() =>
                  void run(async () => {
                    const { code } = await post<{ code: string }>(`/classrooms/${room.id}/screen`);
                    setLink({ note: `Open this on the ${room.name} classroom screen:`, link: `${location.origin}/classroom#${code}` });
                    scrollTo({ top: 0 });
                  })
                }
              >
                Connect a screen
              </button>
            </li>
          ))}
        </ul>
        <details>
          <summary>Add a classroom</summary>
          <Form button="Add" onSend={(form) => post("/classrooms", form).then(classrooms.reload)}>
            <Field label="Name" name="name" maxLength={40} />
          </Form>
        </details>
      </section>
      <section className="card">
        <h2>Children</h2>
        <ul className="rows">
          {kids.map((child) => (
            <li key={child.id}>
              <Buddy animal={child.animal} scarf={child.scarf} awake />
              <span className="grow">
                <strong>{child.name}</strong>
                <br />
                {child.animal}, {child.scarf} scarf
              </span>
            </li>
          ))}
        </ul>
        <details>
          <summary>Add a child</summary>
          <Form
            button="Add"
            onSend={(form) =>
              post("/children", { ...form, classroom_id: Number(form.classroom_id) }).then(children.reload)
            }
          >
            <Field label="Name" name="name" maxLength={80} />
            <Choose label="Classroom" name="classroom_id" options={rooms} />
            <Choose label="Animal" name="animal" options={plain(animals)} />
            <Choose label="Scarf" name="scarf" options={plain(scarfNames)} />
          </Form>
        </details>
      </section>
      <section className="card">
        <h2>Invite someone</h2>
        <Form
          button="Create invitation"
          onSend={async (form) => {
            const { person, invitation } = await post<{ person: Person; invitation: string }>("/people", {
              name: form.name,
              role,
              child_ids: role === "parent" ? [Number(form.child)] : [],
            });
            setLink({ note: `Send this private link to ${person.name}. It works once.`, link: `${location.origin}/join#${invitation}` });
            scrollTo({ top: 0 });
          }}
        >
          <Field label="Name" name="name" maxLength={80} />
          <label>
            Role
            <select value={role} onChange={(event) => setRole(event.target.value)}>
              <option value="parent">Parent</option>
              <option value="staff">Gate staff</option>
              <option value="admin">School admin</option>
            </select>
          </label>
          {role === "parent" && <Choose label="Their child" name="child" options={kids} />}
        </Form>
      </section>
      <section className="card">
        <h2>Blocks</h2>
        <p>A block always beats a permission. Check the spelling: it must match the adult's name.</p>
        <ul className="rows">
          {blocks.data
            ?.filter((block) => !block.lifted_at)
            .map((block) => (
              <li key={block.id}>
                <span className="grow">
                  <strong>{block.name}</strong> may not collect {nameOf(block.child_id)}
                  <br />
                  {block.reason}
                </span>
                <button className="quiet" onClick={() => void run(() => post(`/blocks/${block.id}/lift`).then(blocks.reload))}>
                  Lift
                </button>
              </li>
            ))}
        </ul>
        <details>
          <summary>Add a block</summary>
          <Form
            button="Block"
            onSend={(form) => post("/blocks", { ...form, child_id: Number(form.child_id) }).then(blocks.reload)}
          >
            <Choose label="Child" name="child_id" options={kids} />
            <Field label="Adult's full name" name="name" maxLength={80} />
            <Field label="Reason (only admins see this)" name="reason" maxLength={300} />
          </Form>
        </details>
      </section>
    </>
  );
}
