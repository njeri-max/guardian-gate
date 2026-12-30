import jsQR from "jsqr";
import { useEffect, useRef, useState } from "react";
import { post, type GateChild, type Pickup } from "./api";
import { Buddy } from "./Buddy";
import { demo } from "./Demo";
import { Field, Form, Problem, useAction, useLoad } from "./ui";

export function Gate() {
  const children = useLoad<GateChild[]>("/gate/children", 5);
  const pickups = useLoad<Pickup[]>("/pickups", 5);
  const [current, setCurrent] = useState<number>();
  const [scanning, setScanning] = useState(false);
  const [told, setTold] = useState("");
  const { busy, error, run, clear } = useAction();
  const refresh = () => Promise.all([children.reload(), pickups.reload()]);
  const pickup = pickups.data?.find((each) => each.id === current);
  const waiting = children.data?.filter((row) => row.status !== "released") ?? [];

  const start = (path: string, body: unknown) =>
    run(async () => {
      try {
        const opened = await post<Pickup>(path, body);
        setCurrent(opened.id);
      } finally {
        await refresh();
      }
    });
  useEffect(() => {
    const code = demo.takePass();
    if (code) void start("/gate/scan", { code });
  }, []);
  const step = (name: string) =>
    run(async () => {
      try {
        await post(`/pickups/${current}/${name}`);
        if (name !== "confirm") setCurrent(undefined);
      } finally {
        await refresh();
      }
    });

  if (error?.reason)
    return (
      <section className="card stop" role="alert">
        <h2>✋ Stop. Do not release.</h2>
        <p className="lead">{error.message}</p>
        <button
          onClick={() => {
            clear();
            setCurrent(undefined);
          }}
        >
          Back to the gate
        </button>
      </section>
    );

  if (pickup && (pickup.status === "awaiting_check" || pickup.status === "confirmed"))
    return (
      <section className="card">
        <div className="heading">
          <Buddy animal={pickup.child.animal} scarf={pickup.child.scarf} awake={pickup.status === "confirmed"} />
          <h2>{pickup.status === "confirmed" ? `${pickup.child.name}'s buddy is awake` : "Check the person"}</h2>
        </div>
        <p className="lead">
          <strong>{pickup.adult.name}</strong> is collecting <strong>{pickup.child.name}</strong>
        </p>
        {pickup.without_pass_reason && <p>📝 No pass: {pickup.without_pass_reason}</p>}
        <Problem>{error?.message}</Problem>
        {pickup.status === "awaiting_check" ? (
          <>
            <p className="good">✓ Permission is valid. Now compare their face with their ID or the school's record.</p>
            <button className="big" disabled={busy} onClick={() => void step("confirm")}>
              This is {pickup.adult.name}: confirm
            </button>
            <button className="quiet" disabled={busy} onClick={() => void step("reject")}>
              Not the same person
            </button>
          </>
        ) : (
          <>
            <button className="big" disabled={busy} onClick={() => void step("release")}>
              {pickup.child.name} has been handed over
            </button>
            <button className="quiet" disabled={busy} onClick={() => void step("cancel")}>
              Stop this pickup
            </button>
          </>
        )}
        <button className="link" onClick={() => setCurrent(undefined)}>
          Back
        </button>
      </section>
    );

  return (
    <>
      <section className="card">
        <h2>Scan a pass</h2>
        <Problem>{error?.message}</Problem>
        {scanning ? (
          <Camera
            found={(code) => {
              setScanning(false);
              void start("/gate/scan", { code });
            }}
            close={() => setScanning(false)}
          />
        ) : (
          <button className="big" disabled={busy} onClick={() => setScanning(true)}>
            📷 Open the camera
          </button>
        )}
        <details>
          <summary>Type the code instead</summary>
          <Form button="Check code" onSend={({ code }) => start("/gate/scan", { code })}>
            <Field label="Code" name="code" maxLength={100} autoComplete="off" />
          </Form>
        </details>
      </section>
      <section className="card">
        <h2>{waiting.length ? `Still here: ${waiting.length}` : "Everyone has gone home 🌙"}</h2>
        <Problem>{children.error}</Problem>
        {told && <p className="good" role="status">{told}</p>}
        <ul className="rows">
          {children.data?.map((row) => (
            <li key={row.child.id} className={row.status === "released" ? "done" : ""}>
              <Buddy animal={row.child.animal} scarf={row.child.scarf} awake={row.status === "confirmed"} />
              <span className="grow">
                <strong>{row.child.name}</strong>
                <br />
                {row.status === "released"
                  ? "✓ Gone home"
                  : row.expected.map((adult) => `${adult.name} (${adult.relationship})`).join(", ") ||
                    "⚠ Nobody expected. Call the family."}
              </span>
              {row.status === null && row.expected.length > 0 && (
                <details>
                  <summary>No phone</summary>
                  <Form
                    button="Continue"
                    onSend={({ adult, reason }) =>
                      start("/gate/without-pass", { child_id: row.child.id, adult_id: Number(adult), reason })
                    }
                  >
                    <label>
                      Adult
                      <select name="adult">
                        {row.expected.map((adult) => (
                          <option key={adult.id} value={adult.id}>
                            {adult.name}
                          </option>
                        ))}
                      </select>
                    </label>
                    <Field label="Reason" name="reason" maxLength={300} placeholder="Phone is dead. ID checked." />
                  </Form>
                </details>
              )}
              {row.status === null && (
                <button
                  className="quiet"
                  disabled={busy}
                  aria-label={`Tell the parents that ${row.child.name} is still here`}
                  onClick={() =>
                    void run(async () => {
                      setTold("");
                      const { parents_told } = await post<{ parents_told: number }>(`/gate/children/${row.child.id}/late`);
                      setTold(
                        parents_told
                          ? `✓ ${row.child.name}'s parents have a message in the app. Phone them too.`
                          : `⚠ ${row.child.name} has no parent account. Phone the family now.`,
                      );
                    })
                  }
                >
                  Tell the parents
                </button>
              )}
              {row.pickup_id && row.status !== "released" && (
                <button className="quiet" onClick={() => setCurrent(row.pickup_id!)}>
                  Continue
                </button>
              )}
            </li>
          ))}
        </ul>
        <details>
          <summary>When a child is still waiting</summary>
          <ol>
            <li>Keep the child at school, somewhere calm, with two members of staff.</li>
            <li>Press “Tell the parents”. Call them, then the family's other contacts.</li>
            <li>Never release to someone new without the parents' permission here.</li>
            <li>If nobody answers, follow your school's child protection policy.</li>
          </ol>
        </details>
      </section>
    </>
  );
}

function Camera({ found, close }: { found: (code: string) => void; close: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const report = useRef(found);
  report.current = found;
  const [problem, setProblem] = useState("");
  useEffect(() => {
    let stream: MediaStream | undefined;
    let stopped = false;
    let timer: ReturnType<typeof setInterval> | undefined;
    const canvas = document.createElement("canvas");
    const look = () => {
      const view = video.current;
      const pen = canvas.getContext("2d", { willReadFrequently: true });
      if (!view?.videoWidth || !pen) return;
      const scale = Math.min(1, 800 / view.videoWidth);
      canvas.width = view.videoWidth * scale;
      canvas.height = view.videoHeight * scale;
      pen.drawImage(view, 0, 0, canvas.width, canvas.height);
      const image = pen.getImageData(0, 0, canvas.width, canvas.height);
      const code = jsQR(image.data, image.width, image.height)?.data;
      if (code && !stopped) {
        stopped = true;
        clearInterval(timer);
        report.current(code);
      }
    };
    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        if (stopped) return stream.getTracks().forEach((track) => track.stop());
        video.current!.srcObject = stream;
        await video.current!.play();
        timer = setInterval(look, 200);
      } catch {
        if (!stopped) setProblem("The camera could not open. Allow it in your browser, or type the code.");
      }
    })();
    return () => {
      stopped = true;
      clearInterval(timer);
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, []);
  return (
    <>
      <Problem>{problem}</Problem>
      <video ref={video} playsInline muted aria-label="Camera view" />
      <button className="quiet" onClick={close}>
        Close the camera
      </button>
    </>
  );
}
