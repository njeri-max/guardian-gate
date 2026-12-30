import type { ReactNode } from "react";

// Every buddy is the same paper puppet with different features, so they all move alike.
type Look = { back?: ReactNode; front?: ReactNode; headY?: number; headR?: number };
const pair = (x: number, draw: (x: number) => ReactNode) => (
  <>
    {draw(100 - x)}
    {draw(100 + x)}
  </>
);
const roundEars = (x: number, y: number, r: number) =>
  pair(x, (at) => <circle key={at} cx={at} cy={y} r={r} />);
const pointedEars = (
  <path d="M62 62C44 44 44 22 52 12 70 20 80 36 82 50ZM138 62C156 44 156 22 148 12 130 20 120 36 118 50Z" />
);
const line = { fill: "none", strokeWidth: 3.5 };

const looks: Record<string, Look> = {
  elephant: {
    back: (
      <g className="light">
        <path d="M66 62C30 34 2 58 8 96 14 128 48 134 66 112ZM134 62C170 34 198 58 192 96 186 128 152 134 134 112Z" />
      </g>
    ),
    front: <path d="M88 96C84 122 84 146 72 158 64 168 76 180 88 172 108 158 112 128 112 96" />,
  },
  lion: {
    back: (
      <path
        className="dark"
        d="M100 18q16-14 30 2 20-4 24 16 20 6 14 26 16 14 2 30 8 20-12 26 0 20-20 20-10 16-26 6-12 12-24 0-16 10-26-6-20 0-20-20-20-6-12-26-14-16 2-30-6-20 14-26 4-20 24-16 14-16 30-2Z"
      />
    ),
    front: <Muzzle />,
  },
  tortoise: {
    back: (
      <g className="dark">
        <path d="M30 206C16 120 58 92 100 92 142 92 184 120 170 206Z" />
        <path d="M40 150l28 8M160 150l-28 8M58 112l18 22M142 112l-18 22" {...line} />
      </g>
    ),
    front: <path d="M84 104q16 14 32 0" {...line} />,
    headY: 80,
    headR: 36,
  },
  giraffe: {
    back: (
      <>
        <path d="M84 30V6M116 30V6" fill="none" />
        {roundEars(16, 6, 7)}
        <path d="M66 50L36 38 62 66ZM134 50L164 38 138 66Z" />
        <path d="M82 80h36l8 80H74Z" />
      </>
    ),
    front: (
      <>
        <ellipse className="light" cx="100" cy="76" rx="24" ry="16" />
        <path d="M92 74v2M108 74v2" />
        <g className="dark spots">
          <circle cx="92" cy="106" r="7" />
          <circle cx="110" cy="122" r="7" />
        </g>
      </>
    ),
    headY: 54,
    headR: 33,
  },
  zebra: {
    back: (
      <>
        {pointedEars}
        <path className="dark" d="M84 46q0-34 16-38 16 4 16 38Z" />
      </>
    ),
    front: (
      <>
        <path d="M100 48v18M84 50l6 14M116 50l-6 14M54 84l16 4M146 84l-16 4M56 100l14-2M144 100l-14-2" strokeWidth={6} />
        <ellipse className="dark" cx="100" cy="118" rx="26" ry="18" />
        <path d="M92 114v3M108 114v3" />
      </>
    ),
  },
  hippo: {
    back: roundEars(36, 48, 12),
    front: (
      <>
        <rect className="light" x="50" y="96" width="100" height="44" rx="22" />
        <path d="M80 110v5M120 110v5M74 126q26 12 52 0" {...line} />
      </>
    ),
  },
  rhino: {
    back: pointedEars,
    front: (
      <>
        <ellipse className="light" cx="100" cy="120" rx="34" ry="20" />
        <path className="paper" d="M88 112Q92 84 104 68 112 90 112 112Z" />
        <path d="M86 128q14 8 28 0" {...line} />
      </>
    ),
  },
  monkey: {
    back: <g className="light">{roundEars(50, 88, 19)}</g>,
    front: (
      <>
        <ellipse className="light" cx="100" cy="112" rx="32" ry="22" />
        <path d="M94 104v2M106 104v2M82 116q18 14 36 0" {...line} />
        <path d="M94 42q6-18 18-14" fill="none" />
      </>
    ),
  },
  flamingo: {
    back: (
      <>
        <path d="M110 70C150 86 134 116 116 128 106 138 106 150 112 160H84C76 130 100 116 106 104 110 96 98 88 90 82Z" />
        <path className="dark" d="M56 172C20 160 18 200 44 212 60 214 70 200 72 186Z" />
      </>
    ),
    front: (
      <>
        <path className="paper" d="M74 58C50 58 42 74 46 92 56 88 70 84 80 80Z" />
        <path d="M46 92C44 82 46 74 51 69L64 84Z" fill="#5a1650" />
      </>
    ),
    headY: 60,
    headR: 28,
  },
  cheetah: {
    back: roundEars(36, 50, 14),
    front: (
      <>
        <Muzzle />
        <path d="M78 98q-4 14 2 24M122 98q4 14-2 24" {...line} />
        <g className="dark spots">
          <circle cx="100" cy="54" r="4" />
          <circle cx="84" cy="60" r="4" />
          <circle cx="116" cy="60" r="4" />
          <circle cx="62" cy="104" r="4" />
          <circle cx="138" cy="104" r="4" />
        </g>
      </>
    ),
  },
  warthog: {
    back: (
      <>
        {pointedEars}
        <path className="dark" d="M78 48L70 18 88 32 100 8 112 32 130 18 122 48Z" />
      </>
    ),
    front: (
      <>
        <path className="paper" d="M66 122C46 124 42 106 48 94 54 106 62 110 72 110ZM134 122C154 124 158 106 152 94 146 106 138 110 128 110Z" />
        <ellipse className="light" cx="100" cy="116" rx="30" ry="19" />
        <path d="M90 114v5M110 114v5" strokeWidth={7} />
      </>
    ),
  },
  ostrich: {
    back: (
      <>
        <path d="M90 28L82 8M100 26V4M110 28l8-20" fill="none" />
        <path d="M90 80h20l6 80H84Z" />
        <path
          className="dark"
          d="M60 176c-30-8-36 14-24 20-10 14 8 24 20 16h88c12 8 30-2 20-16 12-6 6-28-24-20-16-22-64-22-80 0Z"
        />
      </>
    ),
    front: <path className="paper" d="M80 68h40L100 92Z" />,
    headY: 54,
    headR: 29,
  },
};

function Muzzle() {
  return (
    <>
      <ellipse className="light" cx="100" cy="112" rx="26" ry="17" />
      <path d="M92 102h16l-8 8Z" fill="#5a1650" />
      <path d="M100 110v6M100 116q-9 8-16 0M100 116q9 8 16 0" {...line} />
    </>
  );
}

const scarves: Record<string, ReactNode> = {
  stripes: <path d="M74 142l-4 22M90 146l-2 22M106 147l2 22M122 143l6 22" strokeWidth={7} />,
  spots: (
    <g className="dots">
      {[66, 84, 102, 120, 136].map((x, i) => (
        <circle key={x} cx={x} cy={156 + (i % 2) * 4} r="4.5" />
      ))}
    </g>
  ),
  zigzag: <path d="M58 158l10-10 11 14 11-14 11 14 11-14 11 14 11-14 9 9" fill="none" strokeWidth={5} />,
  checks: <path d="M58 156q42 14 84 0M76 143v24M92 147v23M108 147v23M124 143v24" fill="none" strokeWidth={4} />,
};

export function Buddy({ animal, scarf, awake = false }: { animal: string; scarf: string; awake?: boolean }) {
  const { back, front, headY = 88, headR = 46 } = looks[animal] ?? looks.elephant!;
  const eye = headR * 0.42;
  const puppet = (
    <>
      <path d="M62 226C52 180 62 146 100 146 138 146 148 180 138 226 130 240 70 240 62 226Z" />
      <path d="M66 170C40 172 36 190 44 200 56 204 66 196 70 188ZM134 170C160 172 164 190 156 200 144 204 134 196 130 188Z" className="arms" />
      {back}
      <circle cx="100" cy={headY} r={headR} />
      {front}
    </>
  );
  return (
    <svg
      className={`buddy ${awake ? "awake" : "asleep"}`}
      viewBox="-10 -20 220 320"
      role="img"
      aria-label={`${animal} with a ${scarf} scarf, ${awake ? "awake" : "asleep"}`}
    >
      <g className="puppet">
        <path className="stick" d="M100 225V330" />
        <g className="edge" aria-hidden="true">{puppet}</g>
        <g className="ink">
          {puppet}
          <g className={`scarf ${scarf}`}>
            <path className="cloth" d="M56 142C80 152 120 152 144 142L148 164C120 176 80 176 52 164Z" />
            <g className="pattern">{scarves[scarf]}</g>
          </g>
          <g className="eyes-shut">
            {pair(eye, (x) => (
              <path key={x} d={`M${x - 7} ${headY - 4}q7 8 14 0`} {...line} />
            ))}
          </g>
          <g className="eyes-open">
            {pair(eye, (x) => (
              <g key={x}>
                <circle cx={x} cy={headY - 5} r="11" className="paper" />
                <circle cx={x} cy={headY - 4} r="5.5" fill="#5a1650" />
              </g>
            ))}
          </g>
        </g>
      </g>
    </svg>
  );
}
export const animals = Object.keys(looks);
export const scarfNames = Object.keys(scarves);
