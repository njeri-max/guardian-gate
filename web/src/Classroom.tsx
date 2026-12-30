import { useEffect, useState } from "react";
import { post } from "./api";
import { Buddy } from "./Buddy";

type Seen = { animal: string; scarf: string; awake: boolean };

export function Classroom() {
  const [buddies, setBuddies] = useState<Seen[]>();
  const [connected, setConnected] = useState(true);
  const [problem, setProblem] = useState("");
  useEffect(() => {
    let live: EventSource | undefined;
    let retry: ReturnType<typeof setTimeout>;
    let stopped = false;
    const listen = () => {
      if (stopped) return;
      live = new EventSource("/api/screen/live");
      live.onmessage = (event) => {
        setBuddies(JSON.parse(event.data));
        setConnected(true);
      };
      live.onerror = () => {
        setConnected(false);
        // The browser retries dropped connections, but not refused ones.
        if (live?.readyState === EventSource.CLOSED) retry = setTimeout(listen, 5000);
      };
    };
    (async () => {
      const code = location.hash.slice(1);
      if (code) {
        try {
          await post("/screen/open", { code });
          history.replaceState(null, "", "/classroom"); // do not leave the code on display
        } catch (error) {
          setProblem((error as Error).message);
        }
      }
      listen();
    })();
    return () => {
      stopped = true;
      clearTimeout(retry);
      live?.close();
    };
  }, []);

  return (
    <main className={buddies && buddies.length > 6 ? "classroom full" : "classroom"} aria-live="polite">
      {buddies?.map((buddy) => (
        <div key={`${buddy.animal} ${buddy.scarf}`} className={buddy.awake ? "spot up" : "spot"}>
          <Buddy {...buddy} />
          {buddy.awake && <span className="stars" aria-hidden="true">✳ ✳ ✳</span>}
        </div>
      ))}
      {buddies?.length === 0 && <p className="night">Good night, buddies 🌙</p>}
      {!buddies && <p className="night">{problem || "Waking up the screen…"}</p>}
      {!connected && buddies && <p className="offline">Reconnecting…</p>}
    </main>
  );
}
