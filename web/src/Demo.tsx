import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { get, post, type Role } from "./api";
import { Problem, useAction } from "./ui";

/** The pretend school this browser is visiting. The key opens nothing real. */
export const demo = {
  key: () => localStorage.getItem("demoKey"),
  end: () => localStorage.removeItem("demoKey"),
  async start() {
    const { key } = await post<{ key: string }>("/demo");
    localStorage.setItem("demoKey", key);
    await demo.enter("parent");
  },
  async enter(role: Role) {
    try {
      await post("/demo/enter", { key: demo.key(), role });
    } catch (error) {
      if ((error as { status?: number }).status === 404) demo.end();
      throw error;
    }
  },
  /** On one device a camera cannot scan its own screen, so the pass is carried over. */
  carryPass: (code: string) => sessionStorage.setItem("demoPass", code),
  takePass() {
    const code = sessionStorage.getItem("demoPass");
    sessionStorage.removeItem("demoPass");
    return code;
  },
};

const people: { role: Role; name: string; story: string }[] = [
  { role: "parent", name: "Parent", story: "You are Wambui, Amina's mother. You have allowed Aunt Mary to collect her today. Try asking Owl about tomorrow, or become the aunt." },
  { role: "guardian", name: "Aunt", story: "You are Mary, Amina's aunt. Open your pass, then take it to the gate." },
  { role: "staff", name: "Gate", story: "You are Daniel, at the school gate. Check the person, confirm, and watch the classroom screen wake up." },
  { role: "admin", name: "Office", story: "You are Grace, in the school office. See today's history, or block someone and try the pickup again." },
];

export function DemoBar({ role, changed }: { role?: Role; changed: () => Promise<void> }) {
  const { busy, error, run } = useAction();
  const [picture, setPicture] = useState("");
  const key = demo.key();
  useEffect(() => {
    if (key) void QRCode.toDataURL(`${location.origin}/demo#${key}`, { width: 400, margin: 2 }).then(setPicture);
  }, [key]);
  if (!key) return <Problem>{error?.message}</Problem>;
  return (
    <aside className="demo" aria-label="Demo">
      <div className="people">
        {people.map((person) => (
          <button
            key={person.role}
            className="quiet"
            disabled={busy}
            aria-current={role === person.role ? "page" : undefined}
            onClick={() => void run(() => demo.enter(person.role).then(changed))}
          >
            {person.name}
          </button>
        ))}
        <a href="/classroom" target="_blank" rel="noreferrer">
          Classroom ↗
        </a>
      </div>
      <Problem>{error?.message}</Problem>
      <p>{people.find((person) => person.role === role)?.story ?? "Choose who you want to be."}</p>
      <details>
        <summary>📱 Use your phone as the aunt</summary>
        {picture && <img src={picture} alt="QR code that opens this demo on a phone" />}
        <p>Scan this with your phone. Then open the gate here and scan the pass on your phone.</p>
      </details>
      <small>This school is only yours and is pretend. Please use made-up names: it is deleted after a day.</small>
    </aside>
  );
}

export function TryDemo({ started }: { started: () => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const { busy, error, run } = useAction();
  useEffect(() => void get<{ open: boolean }>("/demo").then((answer) => setOpen(answer.open), () => setOpen(false)), []);
  if (!open) return null;
  return (
    <div className="try">
      <button className="big" disabled={busy} onClick={() => void run(() => demo.start().then(started))}>
        🎒 Try it with a pretend school
      </button>
      <Problem>{error?.message}</Problem>
      <p>No account needed. Play the parent, the aunt, the gate and the classroom.</p>
    </div>
  );
}
