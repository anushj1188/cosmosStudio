// Recurring end-card: lotus glides from the outro position to center,
// then "SUBSCRIBE" + supporting chips bloom from it. Stitch after any verse.
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { RiggedBG, RiggedChar } from "./RiggedSvg";

const BG     = "#0e3b44";
const ACCENT = "#ffd54a";
const HOT    = "#ff6a3d";
const CREAM  = "#f5ecd4";
const MAROON = "#7a1f2b";

// Lotus start position in the outro (top:120, left:260, width:200 → center ≈ (360, 220)).
// Lotus end position: screen center (720x1280 → 360, 540) scaled up ~1.6x.
const START = { cx: 360, cy: 220, size: 200 };
const END   = { cx: 360, cy: 540, size: 340 };

export const SubscribeCTA: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  // phase 1: lotus glides to center + grows (frames 0–55)
  const glide = spring({ frame, fps, config: { damping: 18, mass: 1.2 } });
  const cx    = interpolate(glide, [0, 1], [START.cx, END.cx]);
  const cy    = interpolate(glide, [0, 1], [START.cy, END.cy]);
  const size  = interpolate(glide, [0, 1], [START.size, END.size]);

  // phase 2: god-rays swell behind lotus (55 →) + headline pop (60 →) + chips (90, 115 →)
  const raysIn = spring({ frame: frame - 45, fps, config: { damping: 14 } });
  const headIn = spring({ frame: frame - 60, fps, config: { damping: 11 } });
  const sub1   = spring({ frame: frame - 90, fps, config: { damping: 12 } });
  const sub2   = spring({ frame: frame - 115, fps, config: { damping: 12 } });

  // gentle lotus breathing after it lands
  const settled = Math.max(0, frame - 55);
  const pulse   = 1 + 0.025 * Math.sin((settled / fps) * 1.8);

  // tail fade: keep last 10 frames clean for stitching
  const tailFade = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames],
    [1, 0.0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <AbsoluteFill style={{ background: BG, opacity: tailFade }}>
      <DotPattern />

      {/* god rays radiating from the centered lotus */}
      <div style={{ position: "absolute", inset: 0, opacity: 0.55 * raysIn }}>
        <RiggedBG src={staticFile("svg/god_rays.svg")} />
      </div>

      {/* lotus — animated from outro position to center */}
      <div
        style={{
          position: "absolute",
          left: cx - size / 2,
          top: cy - size / 2,
          width: size,
          transform: `scale(${pulse})`,
          transformOrigin: "center",
          filter:
            "drop-shadow(0 0 40px rgba(255,213,74,.7)) drop-shadow(0 0 80px rgba(255,180,60,.35))",
        }}
      >
        <RiggedChar src={staticFile("svg/lotus.svg")} width={size} />
      </div>

      {/* headline over the lotus halo */}
      <div
        style={{
          position: "absolute",
          top: 220,
          left: 30,
          right: 30,
          textAlign: "center",
          fontFamily: "Georgia, serif",
          fontWeight: 900,
          fontSize: 60,
          color: ACCENT,
          letterSpacing: 4,
          textShadow: "0 0 36px rgba(255,213,74,.6)",
          transform: `scale(${headIn})`,
          opacity: headIn,
          lineHeight: 1.05,
        }}
      >
        SUBSCRIBE
      </div>

      {/* supporting chips below lotus */}
      <Chip y={900}  bg={CREAM} fg={MAROON} shown={sub1} label="ONE VERSE AT A TIME" />
      <Chip y={990}  bg={HOT}   fg="#fff"   shown={sub2} label="🔔 NEW VERSE EVERY DAY" />
      {/* bell chimes when SUBSCRIBE pops (frame 60) */}
      <Sequence from={60}>
        <Audio src={staticFile("sfx/bell.wav")} volume={0.9} />
      </Sequence>
    </AbsoluteFill>
  );
};

const Chip: React.FC<{ y: number; bg: string; fg: string; shown: number; label: string }> = ({
  y, bg, fg, shown, label,
}) => (
  <div
    style={{
      position: "absolute",
      top: y,
      left: "50%",
      transform: `translateX(-50%) scale(${shown})`,
      padding: "12px 24px",
      background: bg,
      color: fg,
      fontFamily: "Georgia, serif",
      fontWeight: 800,
      fontSize: 22,
      letterSpacing: 2,
      borderRadius: 24,
      boxShadow: "0 6px 20px rgba(0,0,0,.35)",
      whiteSpace: "nowrap",
    }}
  >
    {label}
  </div>
);

const DotPattern: React.FC = () => (
  <svg width="720" height="1280" style={{ position: "absolute", inset: 0, opacity: 0.18 }}>
    <defs>
      <pattern id="s_dots" x="0" y="0" width="28" height="28" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r="1.6" fill="#ffffff" />
      </pattern>
    </defs>
    <rect width="720" height="1280" fill="url(#s_dots)" />
  </svg>
);
