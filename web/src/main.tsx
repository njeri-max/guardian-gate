import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Admin } from "./Admin";
import { ApiError, get, post, type Me } from "./api";
import { Buddy } from "./Buddy";
import { Classroom } from "./Classroom";
import { demo, DemoBar, TryDemo } from "./Demo";
import { Family } from "./Family";
import { Gate } from "./Gate";
import { Protect } from "./Protect";
import "./style.css";
import { Field, Form, Problem } from "./ui";
import { LanguageContext, useWords, type Language } from "./words";

function App() {
  const [me, setMe] = useState<Me | null>();
  const [problem, setProblem] = useState("");
  const [language, setLanguage] = useState<Language>(localStorage.language === "sw" ? "sw" : "en");
  const load = () =>
    get<Me>("/me").then(setMe, (error: ApiError) => {
      if (error.status === 401) setMe(null);
      else setProblem(error.message);
    });
  useEffect(() => {
    const key = location.pathname === "/demo" && location.hash.slice(1);
    if (!key) return void load();
    // A phone that scanned the demo's QR code joins the same pretend school as the aunt.
    localStorage.setItem("demoKey", key);
    history.replaceState(null, "", "/");
    demo.enter("guardian").then(load, (error: ApiError) => {
      setProblem(error.message);
      void load();
    });
  }, []);
  useEffect(() => {
    localStorage.language = language;
    document.documentElement.lang = language;
  }, [language]);

  return (
    <LanguageContext.Provider value={language}>
      <header>
        <a href="/">🐘 GuardianGate</a>
        <button className="link" lang={language === "en" ? "sw" : "en"} onClick={() => setLanguage(language === "en" ? "sw" : "en")}>
          {language === "en" ? "Kiswahili" : "English"}
        </button>
        {me && <LogOut
            done={() => {
              demo.end();
              setMe(null);
            }}
          />}
      </header>
      <main>
        <Problem>{problem}</Problem>
        {me !== undefined && <DemoBar role={me?.roles[0]} changed={load} />}
        {me === null && <Welcome loggedIn={load} />}
        {me && <Home key={me.id} me={me} toGate={() => demo.enter("staff").then(load)} />}
      </main>
      <footer>
        <a href="/protect">🛡️ How we protect children</a>
      </footer>
    </LanguageContext.Provider>
  );
}

function LogOut({ done }: { done: () => void }) {
  const say = useWords();
  return (
    <button className="link" onClick={() => void post("/logout").then(done)}>
      {say("logout")}
    </button>
  );
}

function Welcome({ loggedIn }: { loggedIn: () => Promise<void> }) {
  const say = useWords();
  const [invitation, setInvitation] = useState(location.pathname === "/join" ? location.hash.slice(1) : "");
  const [joined, setJoined] = useState(false);
  return (
    <section className="card welcome">
      <Buddy animal="elephant" scarf="stripes" awake />
      <h1>{say("welcome")}</h1>
      <p className="lead">{say("promise")}</p>
      {!invitation && !demo.key() && <TryDemo started={loggedIn} />}
      {joined && <p className="good">{say("joined")}</p>}
      {invitation ? (
        <Form
          key="join"
          button={say("join")}
          onSend={async (form) => {
            await post("/invitations/accept", { ...form, invitation });
            history.replaceState(null, "", "/");
            setInvitation("");
            setJoined(true);
          }}
        >
          <Field label={say("email")} name="email" type="email" autoComplete="username" />
          <Field label={say("password")} name="password" type="password" minLength={12} maxLength={128} autoComplete="new-password" />
          <p>{say("choosePassword")}</p>
        </Form>
      ) : (
        <Form key="login" button={say("login")} onSend={(form) => post("/login", form).then(loggedIn)}>
          <Field label={say("email")} name="email" type="email" autoComplete="username" />
          <Field label={say("password")} name="password" type="password" maxLength={128} autoComplete="current-password" />
        </Form>
      )}
    </section>
  );
}

function Home({ me, toGate }: { me: Me; toGate: () => Promise<void> }) {
  const pages = [
    ...(me.roles.some((role) => role === "parent" || role === "guardian") ? (["Family"] as const) : []),
    ...(me.roles.some((role) => role === "staff" || role === "admin") ? (["Gate"] as const) : []),
    ...(me.roles.includes("admin") ? (["School"] as const) : []),
  ];
  const [page, setPage] = useState(me.roles.includes("admin") ? "School" : pages[0]);
  return (
    <>
      <p className="who">
        {me.name} · {me.school}
      </p>
      {pages.length > 1 && (
        <nav>
          {pages.map((each) => (
            <button key={each} className="quiet" aria-current={page === each ? "page" : undefined} onClick={() => setPage(each)}>
              {each}
            </button>
          ))}
        </nav>
      )}
      {page === "Family" && <Family me={me} toGate={toGate} />}
      {page === "Gate" && <Gate />}
      {page === "School" && <Admin />}
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>{location.pathname === "/classroom" ? <Classroom /> : location.pathname === "/protect" ? <Protect /> : <App />}</StrictMode>,
);
