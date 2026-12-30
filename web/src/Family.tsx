import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { post, type Adult, type Child, type Me, type Note, type Permission } from "./api";
import { Buddy } from "./Buddy";
import { demo } from "./Demo";
import { Owl } from "./Owl";
import { Field, Form, PrivateLink, Problem, useAction, useLoad } from "./ui";
import { useWords } from "./words";

export function Family({ me, toGate }: { me: Me; toGate: () => Promise<void> }) {
  const say = useWords();
  const parent = me.roles.includes("parent");
  const children = useLoad<Child[]>("/children");
  const permissions = useLoad<Permission[]>("/authorisations", 15);
  const news = useLoad<Note[]>("/notifications", 5);
  const [passFor, setPassFor] = useState<Child>();
  const { error, run } = useAction();
  const active = permissions.data?.filter(
    (each) => each.status === "active" && each.pickup_date >= me.today,
  );
  const mine = active?.filter((each) => each.guardian.id === me.id && each.pickup_date === me.today);
  const given = active?.filter((each) => each.guardian.id !== me.id);

  if (passFor) return <Pass child={passFor} toGate={toGate} close={() => setPassFor(undefined)} />;
  return (
    <>
      <Problem>{error?.message ?? (children.error || permissions.error)}</Problem>
      {me.roles.includes("guardian") && (
        <section className="card">
          <h2>{say("collecting")}</h2>
          {mine?.length === 0 && <p>{say("none")}</p>}
          {mine?.map((each) => (
            <button key={each.id} className="big" onClick={() => setPassFor(each.child)}>
              {say("openPass", { name: each.child.name })}
            </button>
          ))}
        </section>
      )}
      {parent && <Owl today={me.today} changed={permissions.reload} />}
      {parent &&
        children.data?.map((child) => (
          <ChildCard key={child.id} child={child} me={me} changed={permissions.reload} collect={() => setPassFor(child)} />
        ))}
      {parent && (
        <section className="card">
          <h2>{say("allowed")}</h2>
          {given?.length === 0 && <p>{say("none")}</p>}
          <ul className="rows">
            {given?.map((each) => (
              <li key={each.id}>
                <span>
                  <strong>{each.guardian.name}</strong> → {each.child.name}
                  <br />
                  {each.pickup_date}
                </span>
                <button
                  className="quiet"
                  onClick={() => void run(() => post(`/authorisations/${each.id}/cancel`).then(permissions.reload))}
                >
                  {say("cancel")}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {parent && (
        <section className="card" aria-live="polite">
          <h2>{say("news")}</h2>
          {news.data?.length === 0 && <p>{say("none")}</p>}
          {news.data
            ?.filter((note) => note.kind === "released" || note.kind === "late")
            .map((note) => (
              <p key={note.id} className={note.kind === "late" ? "problem" : undefined}>
                {note.kind === "late" ? "📞" : "🌟"} {say(note.kind as "released" | "late", { name: note.child.name })}{" "}
                <small>{new Date(note.at).toLocaleString()}</small>
              </p>
            ))}
        </section>
      )}
    </>
  );
}

function ChildCard({ child, me, changed, collect }: { child: Child; me: Me; changed: () => Promise<void>; collect: () => void }) {
  const say = useWords();
  const adults = useLoad<Adult[]>(`/children/${child.id}/guardians`);
  const [invited, setInvited] = useState<{ name: string; link: string }>();
  return (
    <section className="card">
      <div className="heading">
        <Buddy animal={child.animal} scarf={child.scarf} awake />
        <h2>{say("whoCollects", { name: child.name })}</h2>
      </div>
      {adults.data?.length ? (
        <Form
          button={say("allow")}
          onSend={(form) =>
            post("/authorisations", {
              child_id: child.id,
              guardian_id: Number(form.adult),
              pickup_date: form.day,
            }).then(changed)
          }
        >
          <fieldset>
            <legend className="hidden">{say("whoCollects", { name: child.name })}</legend>
            {adults.data.map((adult, index) => (
              <label key={adult.id} className="choice">
                <input type="radio" name="adult" value={adult.id} defaultChecked={index === 0} />
                <span>
                  <strong>{adult.name}</strong>
                  <br />
                  {adult.relationship}
                </span>
              </label>
            ))}
          </fieldset>
          <Field label={say("day")} name="day" type="date" min={me.today} defaultValue={me.today} />
        </Form>
      ) : (
        adults.data && <p>{say("noAdults")}</p>
      )}
      <Problem>{adults.error}</Problem>
      <button className="quiet" onClick={collect}>
        {say("collectMyself", { name: child.name })}
      </button>
      <details>
        <summary>{say("addAdult")}</summary>
        <Form
          button={say("add")}
          onSend={async (form) => {
            const { invitation } = await post<{ invitation: string }>(`/children/${child.id}/guardians`, form);
            setInvited({ name: form.name ?? "", link: `${location.origin}/join#${invitation}` });
            await adults.reload();
          }}
        >
          <Field label={say("adultName")} name="name" maxLength={80} />
          <Field label={say("relationship")} name="relationship" maxLength={40} />
        </Form>
      </details>
      {invited && (
        <PrivateLink link={invited.link} note={say("shareInvite", { name: invited.name })} copy={say("copy")} copied={say("copied")} />
      )}
    </section>
  );
}

function Pass({ child, toGate, close }: { child: Child; toGate: () => Promise<void>; close: () => void }) {
  const carry = useAction();
  const say = useWords();
  const [picture, setPicture] = useState<{ image: string; code: string; until: number }>();
  const [left, setLeft] = useState(0);
  const [problem, setProblem] = useState("");
  const [round, setRound] = useState(0);

  useEffect(() => {
    let current = true;
    post<{ code: string }>("/passes", { child_id: child.id })
      .then(async ({ code }) => {
        const image = await QRCode.toDataURL(code, { width: 640, margin: 2, errorCorrectionLevel: "M" });
        // Passes last 60 seconds. Replace it at 50, counting on this phone's own clock.
        if (current) setPicture({ image, code, until: Date.now() + 50_000 });
      })
      .catch((error: Error) => {
        if (current) {
          setPicture(undefined);
          setProblem(error.message);
        }
      });
    return () => {
      current = false;
    };
  }, [child.id, round]);

  useEffect(() => {
    if (!picture) return;
    const tick = () => {
      const seconds = Math.max(0, Math.ceil((picture.until - Date.now()) / 1000));
      setLeft(seconds);
      if (seconds === 0) {
        clearInterval(timer);
        setRound((before) => before + 1);
      }
    };
    const timer = setInterval(tick, 500);
    tick();
    return () => clearInterval(timer);
  }, [picture]);

  return (
    <section className="card pass">
      <div className="heading">
        <Buddy animal={child.animal} scarf={child.scarf} awake />
        <h2>{say("passFor", { name: child.name })}</h2>
      </div>
      <Problem>{problem}</Problem>
      {picture && (
        <>
          <img src={picture.image} alt="QR code" data-code={picture.code} />
          <p>{say("newCode", { seconds: left })}</p>
          <p>
            <strong>{say("showStaff")}</strong>
          </p>
          {demo.key() && (
            <button
              className="big"
              disabled={carry.busy}
              onClick={() =>
                void carry.run(() => {
                  demo.carryPass(picture.code);
                  return toGate();
                })
              }
            >
              Take this pass to the gate
            </button>
          )}
          <Problem>{carry.error?.message}</Problem>
        </>
      )}
      <button className="quiet" onClick={close}>
        {say("close")}
      </button>
    </section>
  );
}
