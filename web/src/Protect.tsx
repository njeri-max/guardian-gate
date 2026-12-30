import { useState } from "react";
import { Buddy } from "./Buddy";

const sources = {
  nspcc: {
    name: "NSPCC Learning, United Kingdom",
    title: "Dropping off and picking up before and after school (October 2023)",
    link: "https://learning.nspcc.org.uk/research-resources/schools/safeguarding-considerations-dropping-off-picking-up/",
  },
  children: {
    name: "Office of the Data Protection Commissioner, Kenya",
    title: "Guidance Notes for Processing Children's Data (2025)",
    link: "https://www.odpc.go.ke/wp-content/uploads/2025/11/ODPC-%E2%80%93-Guidance-Note-for-Processing-Childrens-Data.pdf",
  },
  schools: {
    name: "Office of the Data Protection Commissioner, Kenya",
    title: "Guidance Note for the Education Sector (December 2023)",
    link: "https://www.odpc.go.ke/wp-content/uploads/2024/02/ODPC-Guidance-Note-for-the-Education-Sector.pdf",
  },
  unicef: {
    name: "UNICEF Innocenti",
    title: "Guidance on AI and Children 3.0 (December 2025)",
    link: "https://www.unicef.org/innocenti/reports/policy-guidance-ai-children",
  },
};
type Row = { ask: string; from: keyof typeof sources; page?: string; now?: string; todo?: string };
const groups: { title: string; rows: Row[] }[] = [
  {
    title: "Going home with the right person",
    rows: [
      { ask: "Know who may collect each child, and who must not.", from: "nspcc", now: "Parents name the adults they trust, one day at a time. The office can block someone, and a block beats any permission.", todo: "Blocks compare names, so a real school would also need a photo or ID check." },
      { ask: "Never let a child go with someone the parents have not agreed to.", from: "nspcc", now: "Without permission there is no pass, and staff see a clear stop. A member of staff always checks the person." },
      { ask: "When a pickup is late, tell the parents, keep a record, and keep the child at school with two members of staff.", from: "nspcc", now: "One button tells the parents and records it. Staff see the steps on the same page.", todo: "The message appears in the app only. Staff must still phone." },
      { ask: "Update the school's contact details every year.", from: "nspcc", now: "Permissions end after one day, so old ones cannot be reused.", todo: "There is no yearly reminder to review trusted adults." },
    ],
  },
  {
    title: "Looking after information",
    rows: [
      { ask: "Treat family details, such as the names of someone's children and parents, as sensitive.", from: "schools", page: "6", now: "Each school sees only its own records, and each person sees only what their job needs." },
      { ask: "Collect only what is needed.", from: "children", page: "13", now: "No photos, birthdays, addresses or locations of children. The classroom screen gets only an animal, a scarf, and whether it is awake." },
      { ask: "Keep information only as long as it is needed.", from: "children", page: "22", now: "Pretend schools are deleted after a day.", todo: "A real school would need set deletion dates for every kind of record." },
      { ask: "Get a parent's consent, and check it really comes from the parent.", from: "children", page: "14 to 16", now: "Parents join through a private invitation from their school.", todo: "There is no consent form yet." },
      { ask: "Explain privacy in words a child understands.", from: "children", page: "34", now: "The note for children at the top of this page.", todo: "Children have not tested it yet." },
    ],
  },
  {
    title: "Being careful with computer helpers",
    rows: [
      { ask: "Tell people at the start that they are talking to AI, not a human.", from: "unicef", page: "checklist, 5", now: "Owl says it is a computer helper, not a person. Today it uses simple rules, not AI, and it says it is in practice mode." },
      { ask: "Test it for safety.", from: "unicef", page: "checklist, 2", now: "Owl takes an automatic exam of tricky sentences before every release. If it is unsure, it must ask. It cannot allow, release or block anyone." },
      { ask: "Let children take part in the design.", from: "unicef", page: "checklist, 8", todo: "A feedback activity for children is the next step." },
    ],
  },
];
const forChildren = {
  en: {
    title: "For children",
    lines: [
      "🐘 Your animal wakes up when your grown-up is here.",
      "🤫 The big screen never shows your name or your photo.",
      "👀 Someone at school always checks who has come for you.",
      "🙋🏾 If you feel worried, or do not want to go, tell a teacher. You will not be in trouble.",
    ],
    help: "In Kenya, you can call 116 at any time. It is free. They help children.",
  },
  sw: {
    title: "Kwa watoto",
    lines: [
      "🐘 Mnyama wako anaamka mtu wako mzima akifika.",
      "🤫 Skrini kubwa haionyeshi kamwe jina lako wala picha yako.",
      "👀 Mtu wa shuleni huangalia kila mara ni nani amekuja kukuchukua.",
      "🙋🏾 Ukiwa na wasiwasi, au hutaki kwenda, mwambie mwalimu. Hutakuwa na makosa.",
    ],
    help: "Nchini Kenya, unaweza kupiga 116 wakati wowote. Ni bure. Wanasaidia watoto.",
  },
};

export function Protect() {
  const [language, setLanguage] = useState<"en" | "sw">(localStorage.language === "sw" ? "sw" : "en");
  const note = forChildren[language];
  return (
    <>
      <header>
        <a href="/">🐘 GuardianGate</a>
      </header>
      <main className="protect">
        <h1>How we protect children</h1>
        <section className="card" lang={language}>
          <div className="heading">
            <Buddy animal="elephant" scarf="stripes" awake />
            <h2>{note.title}</h2>
          </div>
          <ul className="plain lead">
            {note.lines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          <p className="good">
            📞 {note.help} <a href="tel:116">116</a>
          </p>
          <button className="link" lang={language === "en" ? "sw" : "en"} onClick={() => setLanguage(language === "en" ? "sw" : "en")}>
            {language === "en" ? "Kiswahili" : "English"}
          </button>
        </section>
        <p>
          For grown-ups: we read what child protection experts ask for, and compared it with what GuardianGate really does. <strong>GuardianGate is a showcase with made-up people. It is not ready for real families.</strong>
        </p>
        {groups.map((group) => (
          <section key={group.title} className="card">
            <h2>{group.title}</h2>
            {group.rows.map((row) => (
              <article key={row.ask}>
                <h3>{row.ask}</h3>
                {row.now && <p>✓ {row.now}</p>}
                {row.todo && <p className="todo">○ Not yet: {row.todo}</p>}
                <small>
                  From <a href={sources[row.from].link}>{sources[row.from].name}</a>
                  {row.page && `, ${row.page.startsWith("checklist") ? row.page : `page ${row.page}`}`}
                </small>
              </article>
            ))}
          </section>
        ))}
        <section className="card">
          <h2>Before a real school could use it</h2>
          <ul>
            <li>A data protection impact assessment, and registration with Kenya's data protection office</li>
            <li>A plan for telling that office within 72 hours if information leaks, and telling parents too</li>
            <li>A legal review, the school's agreement and parents' consent</li>
            <li>Password reset, a second login step, tested backups and an outside security check</li>
            <li>A fluent speaker to check the Kiswahili</li>
          </ul>
        </section>
        <section className="card">
          <h2>Where this comes from</h2>
          <ul>
            {Object.values(sources).map((source) => (
              <li key={source.link}>
                <a href={source.link}>{source.title}</a>, {source.name}
              </li>
            ))}
            <li>
              <a href="https://socialprotection.go.ke/node/245">National Child Helpline 116</a>, Government of Kenya
            </li>
          </ul>
          <p>We read the parts of these documents that matter for school pickups, not every page. These are short summaries in our own words. None of these organisations has checked or approved GuardianGate.</p>
        </section>
      </main>
    </>
  );
}
