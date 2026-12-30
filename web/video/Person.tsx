import type { ReactNode } from "react";

/** Paper-puppet people, cut from the same paper as the animal buddies. */
export type Look = "mother" | "aunt" | "staff" | "man" | "stranger" | "girl";
type Style = { skin: string; shirt: string; hair: ReactNode; front?: ReactNode };
const INK = "#5a1650";
const styles: Record<Look, Style> = {
  mother: {
    skin: "#8d5434", shirt: "#0f8a7e",
    hair: <g fill="#f4581c"><path d="M52 92C42 40 70 14 100 14s58 26 48 78C132 66 68 66 52 92Z" /><path d="M108 20c10-22 42-20 40 2-2 16-24 18-36 10" /></g>,
  },
  aunt: {
    skin: "#6f3f28", shirt: "#d8d21a",
    hair: <g fill="#24141c"><circle cx="100" cy="16" r="22" /><path d="M52 94C42 44 70 26 100 26s58 18 48 68C134 68 66 68 52 94Z" /></g>,
    front: <g fill="#f4581c"><circle cx="54" cy="112" r="6" /><circle cx="146" cy="112" r="6" /></g>,
  },
  staff: {
    skin: "#7b4a2e", shirt: "#1646c8",
    hair: <g fill="#14235e"><path d="M54 78C52 40 74 26 100 26s48 14 46 52Z" /><path d="M46 78q54-20 108 0l-4 12q-50-16-100 0Z" /></g>,
    front: <g><rect x="54" y="206" width="30" height="36" rx="5" fill="#fff6e6" /><circle cx="69" cy="219" r="5" fill="#f4581c" /><path d="M61 233h16" /></g>,
  },
  man: {
    skin: "#a0673f", shirt: "#b0246a",
    hair: <path fill="#24141c" d="M54 84C48 42 72 28 100 28s52 14 46 56c-8-18-18-24-46-24S62 66 54 84Z" />,
  },
  stranger: {
    skin: "#b98560", shirt: "#6d68b3",
    hair: <path fill="#4a2c22" d="M52 88C40 60 48 24 84 26 104 8 146 22 150 52c4 14 2 26-2 36-6-18-14-30-30-30-22 8-46 4-54-2-6 8-10 20-12 32Z" />,
    front: <g fill="none" strokeWidth="4"><circle cx="79" cy="95" r="16" /><circle cx="121" cy="95" r="16" /><path d="M95 95h10" /></g>,
  },
  girl: {
    skin: "#7b4a2e", shirt: "#f4581c",
    hair: <g fill="#24141c"><circle cx="50" cy="48" r="24" /><circle cx="150" cy="48" r="24" /><path d="M54 88C48 46 72 30 100 30s52 16 46 58C132 66 68 66 54 88Z" /></g>,
  },
};
const mouths = { happy: "M80 118q20 20 40 0", calm: "M86 122h28", worried: "M84 126q16-12 32 0" };

export function Person({ look, mood = "calm", phone = false, blink = false, lean = 0 }: { look: Look; mood?: keyof typeof mouths; phone?: boolean; blink?: boolean; lean?: number }) {
  const { skin, shirt, hair, front } = styles[look];
  const body = (
    <>
      <path d="M36 320C30 210 56 160 100 160s70 50 64 160Z" fill={shirt} />
      <path d="M84 138h32v32q-16 14-32 0Z" fill={skin} />
      <circle cx="100" cy="92" r="48" fill={skin} />
      {hair}
      {phone && <g transform="translate(140 214) rotate(8)"><rect x="-22" y="-36" width="44" height="72" rx="8" fill={INK} /><rect x="-16" y="-28" width="32" height="54" rx="3" fill="#fff6e6" /><path d="M-10-20h8v8h-8zM2-20h8v8H2zM-10-8h8v8h-8zM4-6h4v4H4z" fill={INK} stroke="none" /><circle cx="-20" cy="22" r="13" fill={skin} /></g>}
    </>
  );
  return (
    <svg viewBox="-10 -30 220 350" className="person" style={{ transform: `rotate(${lean}deg)` }}>
      <g className="cut">{body}</g>
      <g stroke={INK} strokeWidth="5" strokeLinecap="round" strokeLinejoin="round">
        {body}
        {front}
        {blink ? (
          <path d="M72 96h14M114 96h14" />
        ) : (
          <g fill={INK} stroke="none"><circle cx="79" cy="94" r="6.5" /><circle cx="121" cy="94" r="6.5" /></g>
        )}
        <path d={`M${70} ${mood === "worried" ? 78 : 80}l16 ${mood === "worried" ? -6 : -2}M${130} ${mood === "worried" ? 78 : 80}l-16 ${mood === "worried" ? -6 : -2}`} fill="none" strokeWidth="4" />
        <path d={mouths[mood]} fill="none" />
      </g>
    </svg>
  );
}
