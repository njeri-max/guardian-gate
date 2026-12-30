import { useContext, useState, type FormEvent } from "react";
import { post, type Adult, type Child } from "./api";
import { Problem, useAction } from "./ui";
import { LanguageContext, useWords } from "./words";

type Say = "draft" | "which_child" | "which_adult" | "which_day" | "past_day" | "cannot" | "yourself";
type Answer = {
  say: Say;
  child: Child | null;
  guardian: Adult | null;
  pickup_date: string | null;
  children: Child[];
  guardians: Adult[];
  days: string[];
};
type Chosen = { child_id?: number; guardian_id?: number; pickup_date?: string };

/** Fills in the permission form from a sentence. The parent still presses Allow. */
export function Owl({ today, changed }: { today: string; changed: () => Promise<void> }) {
  const say = useWords();
  const language = useContext(LanguageContext);
  const [message, setMessage] = useState("");
  const [chosen, setChosen] = useState<Chosen>({});
  const [answer, setAnswer] = useState<Answer>();
  const [done, setDone] = useState(false);
  const { busy, error, run, clear } = useAction();
  const longDay = (day: string) =>
    new Date(`${day}T12:00`).toLocaleDateString(language === "sw" ? "sw-KE" : "en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

  const ask = (choices: Chosen) =>
    run(async () => {
      setDone(false);
      setChosen(choices);
      setAnswer(await post<Answer>("/owl", { message, ...choices }));
    });
  const send = (event: FormEvent) => {
    event.preventDefault();
    void ask({});
  };
  const forget = () => {
    clear();
    setAnswer(undefined);
    setChosen({});
  };
  const allow = (draft: Answer) =>
    run(async () => {
      await post("/authorisations", {
        child_id: draft.child!.id,
        guardian_id: draft.guardian!.id,
        pickup_date: draft.pickup_date,
      });
      forget();
      setMessage("");
      setDone(true);
      await changed();
    });
  const name = answer?.child?.name ?? "";

  return (
    <section className="card owl">
      <div className="heading">
        <OwlPicture />
        <h2>
          {say("owlTitle")} <span className="tag">{say("owlPractice")}</span>
        </h2>
      </div>
      <p>{say("owlAbout")}</p>
      <form onSubmit={send}>
        <label>
          {say("owlAsk")}
          <input
            required
            maxLength={300}
            autoComplete="off"
            value={message}
            placeholder={say("owlExample")}
            onChange={(event) => {
              setMessage(event.target.value);
              setDone(false);
              forget(); // an old answer must never sit under a new sentence
            }}
          />
        </label>
        <button disabled={busy}>{say("owlSend")}</button>
      </form>
      <div aria-live="polite">
        <Problem>{error?.message}</Problem>
        {done && <p className="good">✓ {say("owlDone")}</p>}
        {answer && (
          <div className="bubble">
            <p>
              <strong>{say(`owl_${answer.say}`, { name })}</strong>
            </p>
            {answer.say === "draft" ? (
              <>
                <p className="lead">
                  {answer.guardian!.name} ({answer.guardian!.relationship}) → {name}
                  <br />
                  {longDay(answer.pickup_date!)}
                </p>
                <button disabled={busy} onClick={() => void allow(answer)}>
                  {say("owlAllow")}
                </button>
                <button className="quiet" disabled={busy} onClick={forget}>
                  {say("owlWrong")}
                </button>
              </>
            ) : (
              <>
                {answer.children.map((child) => (
                  <button key={child.id} className="quiet" disabled={busy} onClick={() => void ask({ ...chosen, child_id: child.id })}>
                    {child.name}
                  </button>
                ))}
                {answer.guardians.map((adult) => (
                  <button key={adult.id} className="quiet" disabled={busy} onClick={() => void ask({ ...chosen, child_id: answer.child!.id, guardian_id: adult.id })}>
                    {adult.name} ({adult.relationship})
                  </button>
                ))}
                {answer.days.map((day) => (
                  <button key={day} className="quiet" disabled={busy} onClick={() => void ask({ child_id: answer.child!.id, guardian_id: answer.guardian!.id, pickup_date: day })}>
                    {longDay(day)}
                  </button>
                ))}
                {answer.days.length > 0 && (
                  <label>
                    {say("otherDay")}
                    <input
                      type="date"
                      min={today}
                      onChange={(event) => {
                        const day = event.target.value;
                        // While someone types a year, the browser briefly reports years like 0002.
                        if (day >= today) void ask({ child_id: answer.child!.id, guardian_id: answer.guardian!.id, pickup_date: day });
                      }}
                    />
                  </label>
                )}
              </>
            )}
          </div>
        )}
      </div>
    </section>
  );
}

const OwlPicture = () => (
  <svg className="buddy awake" viewBox="-6 0 212 212" aria-hidden="true">
    <g className="ink">
      <path d="M40 62C30 40 34 18 40 10 56 18 66 24 100 24s44-6 60-14c6 8 10 30 0 52 16 40 14 132-60 138C26 194 24 102 40 62Z" />
      <path className="dark" d="M36 96C14 120 18 158 40 172 46 146 46 120 36 96ZM164 96c22 24 18 62-4 76-6-26-6-52 4-76Z" />
      <path className="light" d="M66 126q34-22 68 0 6 50-34 62-40-12-34-62Z" />
      <path d="M82 144q8 8 16 0M102 144q8 8 16 0M92 162q8 8 16 0" fill="none" />
      <g className="paper"><circle className="paper" cx="70" cy="76" r="27" /><circle className="paper" cx="130" cy="76" r="27" /></g>
      <circle cx="72" cy="78" r="10" fill="#5a1650" stroke="none" />
      <circle cx="128" cy="78" r="10" fill="#5a1650" stroke="none" />
      <path d="M90 94h20l-10 18Z" fill="#f4581c" />
    </g>
  </svg>
);
