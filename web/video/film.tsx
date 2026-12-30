import { useState, type CSSProperties, type ReactNode } from "react";
import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import { Buddy } from "../src/Buddy";
import "../src/style.css";
import "./film.css";
import { Person } from "./Person";
import taps from "./screens/taps.json";

// Every picture depends only on the time, so the film can be recorded one exact frame at a time.
const pictures = import.meta.glob<string>("./screens/*.png", { eager: true, import: "default", query: "?url" });
// The same film in two shapes: wide for computers, tall for phones.
const tall = new URLSearchParams(location.search).has("tall");
const by = <T,>(wide: T, high: T) => (tall ? high : wide);
document.documentElement.classList.toggle("tall", tall);
const between = (t: number, from: number, to: number) => Math.min(1, Math.max(0, (t - from) / (to - from)));
const soft = (x: number) => x * x * (3 - 2 * x);
const pop = (t: number, at: number, takes = 0.5) => {
  const x = between(t, at, at + takes);
  return x === 0 ? 0 : 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2;
};
const wave = (t: number, seconds: number, shift = 0) => Math.sin(((t + shift) / seconds) * Math.PI * 2);
const blink = (t: number, shift: number) => (t + shift) % 3.7 < 0.14;
const Pop = ({ t, at, style, className = "", children }: { t: number; at: number; style?: CSSProperties; className?: string; children: ReactNode }) => (
  <div className={`at ${className}`} style={{ ...style, scale: pop(t, at), opacity: between(t, at, at + 0.15) }}>{children}</div>
);
/** Slides a person in from one side. */
const Walk = ({ t, at, from, x, width = 380, children }: { t: number; at: number; from: -1 | 1; x: number; width?: number; children: ReactNode }) => {
  const step = soft(between(t, at, at + 1));
  return (
    <div className="at stand" style={{ left: x + (1 - step) * from * 900, width, transform: `translateY(${-Math.abs(Math.sin(step * Math.PI * 4)) * 18 * (1 - step)}px)` }}>{children}</div>
  );
};

type Tap = { name: keyof typeof taps; at: number };
/** A phone showing real pictures of the app, changing at the given times. */
function Phone({ t, x, middle, shows, tap }: { t: number; x: number; middle?: boolean; shows: [number, string][]; tap?: Tap }) {
  const rise = soft(between(t, 0.1, 0.8));
  const press = tap ? between(t, tap.at, tap.at + 0.5) : 0;
  const spot = tap && taps[tap.name];
  return (
    <div className="at phone" style={{ left: by(x, middle ? 245 : 440), top: by(52, 100) + (1 - rise) * by(900, 1500) }}>
      {shows.map(([at, name]) => (
        <img key={name} src={pictures[`./screens/${name}.png`]} style={{ opacity: at === 0 ? 1 : between(t, at, at + 0.25) }} />
      ))}
      {spot && press > 0 && press < 1 && <i className="ring" style={{ left: spot[0]! * 1.42, top: spot[1]! * 1.42, scale: 0.3 + press, opacity: 1 - press }} />}
      {spot && t > tap.at - 0.9 && t < tap.at + 0.6 && (
        <span className="finger" style={{ left: spot[0]! * 1.42, top: spot[1]! * 1.42 + (1 - soft(between(t, tap.at - 0.9, tap.at - 0.2))) * 260, scale: press > 0 && press < 0.5 ? 0.88 : 1, opacity: between(t, tap.at - 0.9, tap.at - 0.6) * (1 - between(t, tap.at + 0.35, tap.at + 0.6)) }}>👆🏾</span>
      )}
    </div>
  );
}

// The same movement as the classroom screen: wriggle, crouch, leap, then sway.
const leap: [number, number, number, number][] = [[0, 46, 1, 0], [0.18, 46, 1, -4], [0.26, 46, 1, 4], [0.42, 58, 0.88, 0], [0.62, -90, 1.08, -6], [0.78, -62, 1, 6], [1, -26, 1, -3]];
function pose(t: number, wakes?: number) {
  if (wakes === undefined || t < wakes) return `translateY(46px) scaleY(${1.015 + 0.015 * wave(t, 8)})`;
  const x = (t - wakes) / 2.2;
  if (x >= 1) {
    const sway = (1 - Math.cos(((t - wakes - 2.2) / 2.6) * Math.PI)) / 2;
    return `translateY(${-26 - 14 * sway}px) rotate(${-3 + 6 * sway}deg)`;
  }
  const next = leap.findIndex(([at]) => at > x);
  const [a, b] = [leap[next - 1]!, leap[next]!];
  const part = soft((x - a[0]) / (b[0] - a[0]));
  const mix = (index: 1 | 2 | 3) => a[index] + (b[index] - a[index]) * part;
  return `translateY(${mix(1)}px) scaleY(${mix(2)}) rotate(${mix(3)}deg)`;
}
const Animal = ({ t, animal, scarf, wakes, x, width, y = 0 }: { t: number; animal: string; scarf: string; wakes?: number; x: number; width: number; y?: number }) => (
  <div className="at animal" style={{ left: x, width, bottom: by(150, 480) + y, "--pose": pose(t, wakes) } as CSSProperties}>
    {wakes !== undefined && t > wakes + 1.2 && <span className="chalk" style={{ opacity: 0.75 + 0.25 * wave(t, 1.6), scale: 1.1 + 0.1 * wave(t, 1.6) }}>✳ ✳ ✳</span>}
    <Buddy animal={animal} scarf={scarf} awake={wakes !== undefined && t >= wakes + 0.3} />
  </div>
);
const Box = ({ t, at, x, y = 250, w = 440, icon, title, children }: { t: number; at: number; x: number; y?: number; w?: number; icon: string; title: string; children: ReactNode }) => (
  <Pop t={t} at={at} className="box" style={{ left: x, top: y, width: w }}><b className="icon">{icon}</b><h2>{title}</h2><p>{children}</p></Pop>
);
const Arrow = ({ t, at, x, y = 430 }: { t: number; at: number; x: number; y?: number }) => (
  <svg className="at" style={{ left: by(x, 485), top: y, width: 110, rotate: by("0deg", "90deg") }} viewBox="0 0 110 60"><path d="M6 32Q50 20 98 30M80 12l20 18-22 18" fill="none" stroke="#5a1650" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" pathLength="1" strokeDasharray="1" strokeDashoffset={1 - between(t, at, at + 0.4)} /></svg>
);
const Gate = () => (
  <svg className="at gate" viewBox="0 0 1920 1080" preserveAspectRatio="none">
    <path d="M0 0h1920v1080H0z" fill="#f8e6cc" /><circle cx="1560" cy="230" r="110" fill="#f4a21c" />
    <path d="M1180 830V360l330-150 330 150v470Z" fill="#ffdccc" stroke="#5a1650" strokeWidth="7" strokeLinejoin="round" /><path d="M1130 380l380-180 380 180" fill="none" stroke="#5a1650" strokeWidth="22" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M1260 440h130v120h-130zM1630 440h130v120h-130z" fill="#1646c8" stroke="#5a1650" strokeWidth="7" /><path d="M1430 830V600h160v230" fill="#5a1650" />
    <path d="M0 800Q500 760 960 800T1920 790V1080H0Z" fill="#f4581c" /><path d="M0 840Q500 800 960 840T1920 830" fill="none" stroke="#5a1650" strokeWidth="4" strokeDasharray="4 22" strokeLinecap="round" />
  </svg>
);

type Scene = { words: [seconds: number, text: string][]; night?: boolean; draw: (t: number) => ReactNode };
const scenes: Scene[] = [
  { night: true, words: [[5.5, "Every child goes home with the right person."]], draw: (t) => (
    <>
      <Pop t={t} at={0.2} className="title" style={{ left: by(760, 40), top: by(160, 130) }}><h1>GuardianGate</h1><p>Safer, happier school pickups</p></Pop>
      <Animal t={t} animal="elephant" scarf="stripes" wakes={0.7} x={by(210, 240)} width={by(470, 600)} y={20} />
    </>
  ) },
  { words: [[4.2, "Home time is busy, and everyone is in a hurry."], [4.6, "Permission hides in calls, messages and memory."], [4.4, "A familiar face can feel like proof. It is not."]], draw: (t) => (
    <>
      <Gate />
      <Walk t={t} at={0} from={1} x={by(1190, 660)} width={by(380, 300)}><Person look="staff" mood="worried" blink={blink(t, 1)} /></Walk>
      <Walk t={t} at={0.3} from={-1} x={by(40, -10)} width={by(380, 280)}><Person look="man" blink={blink(t, 2)} lean={wave(t, 3)} /></Walk>
      <Walk t={t} at={0.7} from={-1} x={by(390, 210)} width={by(380, 280)}><Person look="aunt" mood="happy" blink={blink(t, 0)} lean={-wave(t, 3.4)} /></Walk>
      <Walk t={t} at={1.1} from={-1} x={by(740, 430)} width={by(380, 280)}><Person look="stranger" mood={t > 9 ? "happy" : "calm"} blink={blink(t, 3)} /></Walk>
      <Walk t={t} at={0.2} from={1} x={by(1570, 880)} width={by(250, 200)}><Person look="girl" mood="worried" blink={blink(t, 1.7)} /></Walk>
      <Pop t={t} at={4.4} className="note" style={{ left: by(50, 40), top: 60, rotate: "-4deg" }}>📞 “Mum called… I think?”</Pop>
      <Pop t={t} at={5.4} className="note" style={{ left: by(690, 340), top: by(190, 210), rotate: "3deg" }}>📋 “Which list is today's?”</Pop>
      <Pop t={t} at={6.4} className="note" style={{ left: by(1330, 60), top: by(50, 360), rotate: "-2deg" }}>💬 “Who said yes?”</Pop>
      <Pop t={t} at={9.4} className="mark" style={{ left: by(885, 510), top: by(330, 850) }}>?</Pop>
    </>
  ) },
  { words: [[6.4, "GuardianGate turns that into three clear steps."]], draw: (t) => (
    <>
      <Box t={t} at={0.4} x={by(130, 80)} y={by(250, 90)} w={by(480, 920)} icon="1" title="A parent allows">They choose the adult and the day.</Box>
      <Arrow t={t} at={1.5} x={625} y={by(430, 435)} />
      <Box t={t} at={1.8} x={by(735, 80)} y={by(250, 530)} w={by(480, 920)} icon="2" title="The adult shows a pass">It works once, for one minute.</Box>
      <Arrow t={t} at={2.9} x={1227} y={by(430, 875)} />
      <Box t={t} at={3.2} x={by(1335, 80)} y={by(250, 970)} w={by(460, 920)} icon="3" title="A person checks">Staff look at the face, then decide.</Box>
    </>
  ) },
  { words: [[5.2, "1. Amina's mother allows Aunt Mary to collect her today."], [3.6, "Families can use it in English or Kiswahili."]], draw: (t) => (
    <>
      <Walk t={t} at={0} from={-1} x={by(120, 10)} width={by(560, 430)}><Person look="mother" mood="happy" phone blink={blink(t, 1)} lean={wave(t, 4)} /></Walk>
      <Phone t={t} x={1170} shows={[[0, "allow"], [3.1, "allowed"], [5.3, "kiswahili"]]} tap={{ name: "allow", at: 2.6 }} />
      {t > 3.4 && t < 5.2 && <Pop t={t} at={3.4} className="note" style={{ left: by(610, 500), top: by(130, 1040), rotate: "-4deg" }}>✓ Allowed for today</Pop>}
      <Pop t={t} at={5.7} className="note" style={{ left: by(800, 560), top: by(130, 1040), rotate: "-4deg" }}>Karibu!</Pop>
    </>
  ) },
  { words: [[5.4, "2. At the gate, Mary opens her pass. It changes every minute."]], draw: (t) => (
    <>
      <Walk t={t} at={0} from={-1} x={by(120, 10)} width={by(560, 430)}><Person look="aunt" mood="happy" phone blink={blink(t, 2)} lean={wave(t, 4)} /></Walk>
      <Phone t={t} x={1170} shows={[[0, "pass"]]} />
      <Pop t={t} at={1.5} className="note" style={{ left: by(730, 500), top: by(110, 1020), rotate: "-4deg" }}>⏱ One minute</Pop>
      <Pop t={t} at={2.3} className="note" style={{ left: by(760, 540), top: by(250, 1180), rotate: "3deg" }}>☝🏾 Works once</Pop>
    </>
  ) },
  { words: [[4.8, "3. Staff scan it, then compare her face with her ID."], [4.4, "The app checks permission. A person always decides."]], draw: (t) => (
    <>
      <Walk t={t} at={0} from={-1} x={by(60, 100)} width={by(440, 350)}><Person look="aunt" mood="happy" blink={blink(t, 2)} /></Walk>
      <Walk t={t} at={0.2} from={-1} x={by(520, 610)} width={by(440, 350)}><Person look="staff" mood={t > 6.8 ? "happy" : "calm"} phone blink={blink(t, 1)} lean={-2 + wave(t, 5)} /></Walk>
      <Phone t={t} x={1150} middle shows={[[0, "check"], [6.9, "handover"]]} tap={{ name: "check", at: 6.4 }} />
    </>
  ) },
  { night: true, words: [[5, "In the classroom, Amina's elephant wakes up!"], [4.6, "No names, no photos, no alerts. Only joy."]], draw: (t) => (
    <>
      <Animal t={t + 1} animal="lion" scarf="spots" x={by(90, 0)} width={by(330, 340)} />
      <Animal t={t + 3} animal="giraffe" scarf="checks" x={by(410, 90)} width={by(330, 290)} y={by(0, 330)} />
      <Animal t={t} animal="elephant" scarf="stripes" wakes={1.2} x={by(760, 310)} width={by(400, 460)} y={by(0, 60)} />
      <Animal t={t + 2} animal="zebra" scarf="zigzag" x={by(1190, 700)} width={by(330, 290)} y={by(0, 330)} />
      <Animal t={t + 4} animal="tortoise" scarf="spots" x={by(1510, 740)} width={by(330, 340)} />
    </>
  ) },
  { words: [[5.2, "Amina goes home, and her mother knows at once."]], draw: (t) => (
    <>
      <Walk t={t} at={0} from={-1} x={by(90, 10)} width={by(440, 420)}><Person look="aunt" mood="happy" blink={blink(t, 1)} lean={2 * wave(t, 2)} /></Walk>
      <Walk t={t} at={0.2} from={-1} x={by(510, 560)} width={by(300, 270)}><Person look="girl" mood="happy" blink={blink(t, 2)} lean={-3 * wave(t, 1.6)} /></Walk>
      <Phone t={t} x={1170} shows={[[0, "news"]]} />
      <Pop t={t} at={1.4} className="note" style={{ left: by(730, 20), top: by(110, 600), rotate: "-4deg" }}>🌟 Home safely</Pop>
    </>
  ) },
  { words: [[4.4, "What if someone copies the pass? It is refused."], [4.4, "A blocked person is stopped, even with permission."], [4.6, "Dead phone? Staff write why, and still check the person."]], draw: (t) => (
    <>
      {t < 8.7 ? (
        <Walk t={t} at={0} from={-1} x={by(120, 10)} width={by(560, 430)}><Person look="stranger" mood="worried" phone={t < 4.4} blink={blink(t, 1)} /></Walk>
      ) : (
        <Walk t={t} at={8.7} from={-1} x={by(120, 10)} width={by(560, 430)}><Person look="man" mood="calm" blink={blink(t, 1)} /></Walk>
      )}
      <Phone t={t} x={1170} shows={[[0, "copied"], [4.4, "blocked"], [8.8, "nophone"]]} />
      {t < 8.7 && <Pop t={t < 4.4 ? t : t - 4.4} at={0.9} className="mark stopped" style={{ left: by(820, 640), top: by(150, 1070) }}>✋</Pop>}
      <Pop t={t} at={9.7} className="note" style={{ left: by(750, 560), top: by(150, 1060), rotate: "-4deg" }}>🪫 No phone</Pop>
    </>
  ) },
  { words: [[5.4, "The school office sees it all, and any tampering shows."]], draw: (t) => (
    <div className="at laptop" style={{ top: by(60, 330) + (1 - soft(between(t, 0.1, 0.8))) * 900 }}>
      <img src={pictures["./screens/office.png"]} />
    </div>
  ) },
  { words: [[6.6, "Behind the scenes: pages, a rule keeper and a memory."]], draw: (t) => (
    <>
      <Box t={t} at={0.4} x={by(130, 80)} y={by(250, 90)} w={by(480, 920)} icon="📱" title="Pages">What people see and tap.<small>React · TypeScript</small></Box>
      <Arrow t={t} at={1.4} x={625} y={by(430, 435)} />
      <Box t={t} at={1.7} x={by(735, 80)} y={by(250, 530)} w={by(460, 920)} icon="🛡️" title="API">Makes every safety decision.<small>Python · FastAPI</small></Box>
      <Arrow t={t} at={2.7} x={1207} y={by(430, 875)} />
      <Box t={t} at={3} x={by(1315, 80)} y={by(250, 970)} w={by(480, 920)} icon="🗄️" title="Database">Remembers, with a sealed history.<small>PostgreSQL</small></Box>
    </>
  ) },
  { words: [[4.4, "Every change is tested automatically before it goes live."], [3.6, "If one check fails, the old version keeps running."]], draw: (t) => {
    const stops = [["✏️", "Change"], ["🔍", "Quality"], ["🧪", "Rules"], ["🎭", "Browser"], ["📦", "Package"], ["🌍", "Live"]] as const;
    return (
      <>
        <svg className="at" style={{ left: 0, top: 0, width: by(1920, 1080) }} viewBox={by("0 0 1920 850", "0 0 1080 1440")}><path d={by("M190 400H1730", "M300 140V1290")} stroke="#5a1650" strokeWidth="10" strokeDasharray="4 26" strokeLinecap="round" /><path d={by(`M190 400H${190 + 1540 * between(t, 0.6, 3.9)}`, `M300 140V${140 + 1150 * between(t, 0.6, 3.9)}`)} stroke="#1646c8" strokeWidth="14" strokeLinecap="round" /></svg>
        {stops.map(([icon, name], index) => (
          <div key={name} className={`at stop-point ${t > 0.6 + index * 0.66 ? "passed" : ""}`} style={{ left: by(80 + index * 308, 210), ...(tall && { top: 50 + index * 230 }), scale: 1 + 0.18 * Math.sin(between(t, 0.6 + index * 0.66, 1.1 + index * 0.66) * Math.PI) }}>
            <b>{icon}</b><span>{name}</span><em style={{ opacity: between(t, 0.7 + index * 0.66, 0.9 + index * 0.66) }}>✓</em>
          </div>
        ))}
      </>
    );
  } },
  { night: true, words: [[4, "Everyone in it is made up. It is not for real families yet."], [6, "Try every role yourself. It is free, with no account."]], draw: (t) => (
    <>
      <Animal t={t} animal="elephant" scarf="stripes" wakes={-3} x={by(60, 10)} width={by(330, 360)} />
      <Animal t={t} animal="lion" scarf="spots" wakes={0.4} x={by(390, 370)} width={by(300, 340)} />
      <Animal t={t} animal="tortoise" scarf="zigzag" wakes={1} x={by(1530, 720)} width={by(320, 350)} />
      <Pop t={t} at={0.3} className="title end" style={{ left: by(690, 70), top: by(130, 190) }}><h1>GuardianGate</h1><p>guardian-gate.onrender.com</p><p className="by">Made by njeri-max<br />github.com/njeri-max/guardian-gate</p></Pop>
    </>
  ) },
];

const FADE = 0.35;
const lengths = scenes.map((scene) => scene.words.reduce((sum, [seconds]) => sum + seconds, 0));
const starts = lengths.map((_, index) => lengths.slice(0, index).reduce((sum, length) => sum + length, 0));
const total = lengths.reduce((sum, length) => sum + length, 0);

function Film() {
  const [time, setTime] = useState(Number(location.hash.slice(1)) || 0);
  Object.assign(window, { total, starts, seek: (to: number) => flushSync(() => setTime(to)), script: scenes.flatMap((scene) => scene.words.map(([, text]) => text)) });
  return scenes.map((scene, index) => {
    const t = time - starts[index]!;
    if (t < 0 || t >= lengths[index]! + FADE) return null;
    let from = 0;
    const last = index === scenes.length - 1;
    return (
      // The next scene fades in on top of this one.
      <section key={index} className={scene.night ? "scene night-sky" : "scene"} style={{ opacity: index === 0 ? 1 : between(t, 0, FADE), zIndex: index }}>
        {scene.draw(t)}
        {tall && <i className="at panel" />}
        {scene.words.map(([seconds, text], line) => {
          const start = from;
          from += seconds;
          const final = line === scene.words.length - 1;
          if (t < start || (t >= from && !final)) return null;
          return <p key={text} className="words" style={{ opacity: between(t, start, start + 0.3), translate: `0 ${(1 - soft(between(t, start, start + 0.3))) * 30}px` }}>{text}</p>;
        })}
        {last && <i className="at dark" style={{ opacity: between(t, lengths[index]! - 0.5, lengths[index]!) }} />}
      </section>
    );
  });
}
createRoot(document.getElementById("root")!).render(<Film />);
