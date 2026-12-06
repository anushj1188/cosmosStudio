import { useCurrentFrame, useVideoConfig } from "remotion";

type Word = { word: string; start: number; end: number };

const KEYWORDS_HOT = new Set([
  "confession",
  "my",
  "sons",
  "line",
  "dharma",
  "dharma,",
  "nephews,",
]);
const KEYWORDS_COOL = new Set([
  "pandu",
  "pandu.",
  "pāṇḍu",
  "paandu",
  "kurukshetra.",
  "kurukshetra",
]);

export const Captions: React.FC<{ words: Word[] }> = ({ words }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  // active phrase window: ~6 words around current time.
  const activeIdx = findActive(words, t);
  if (activeIdx < 0) return null;

  const WIN = 6;
  const start = Math.max(0, activeIdx - Math.floor(WIN / 2));
  const window = words.slice(start, start + WIN);

  return (
    <div
      style={{
        position: "absolute",
        bottom: 160,
        left: 36,
        right: 36,
        background: "rgba(10,4,22,0.82)",
        borderRadius: 14,
        padding: "18px 22px",
        textAlign: "center",
        fontFamily: "Georgia, serif",
        fontWeight: 700,
        fontSize: 30,
        lineHeight: 1.25,
        color: "#f5ecd4",
        boxShadow: "0 4px 24px rgba(0,0,0,.6)",
        border: "1px solid rgba(255,213,74,.15)",
      }}
    >
      {window.map((w, i) => {
        const active = t >= w.start && t < w.end + 0.15;
        const already = t >= w.end;
        const upcoming = t < w.start;
        const lower = w.word.toLowerCase();
        const hot = KEYWORDS_HOT.has(lower);
        const cool = KEYWORDS_COOL.has(lower);
        const color = hot
          ? "#ffd54a"
          : cool
          ? "#9ac8ff"
          : already
          ? "#f5ecd4"
          : upcoming
          ? "rgba(245,236,212,0.45)"
          : "#ffffff";
        const glow = active
          ? hot
            ? "0 0 14px rgba(255,213,74,.7)"
            : cool
            ? "0 0 14px rgba(154,200,255,.6)"
            : "0 0 10px rgba(255,255,255,.4)"
          : "none";
        const scale = active ? 1.08 : 1;
        return (
          <span
            key={start + i}
            style={{
              display: "inline-block",
              margin: "0 6px",
              color,
              textShadow: glow,
              transform: `scale(${scale})`,
              transition: "transform 80ms ease-out",
            }}
          >
            {w.word}
          </span>
        );
      })}
    </div>
  );
};

function findActive(words: Word[], t: number): number {
  for (let i = 0; i < words.length; i++) {
    if (t >= words[i].start && t < words[i].end + 0.25) return i;
    if (t < words[i].start) return i; // upcoming
  }
  return words.length - 1;
}
