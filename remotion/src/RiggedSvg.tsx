import { useEffect, useState } from "react";
import { continueRender, delayRender } from "remotion";

export type Pose = Record<string, number>;

const cache = new Map<string, string>();

function useSvgText(src: string): string | null {
  const [handle] = useState(() => delayRender(src));
  const [raw, setRaw] = useState<string | null>(cache.get(src) ?? null);

  useEffect(() => {
    if (cache.has(src)) {
      continueRender(handle);
      return;
    }
    fetch(src)
      .then((r) => r.text())
      .then((text) => {
        cache.set(src, text);
        setRaw(text);
        continueRender(handle);
      })
      .catch(() => continueRender(handle));
  }, [src, handle]);

  return raw;
}

function applyPose(raw: string, pose: Pose): string {
  let out = raw;
  for (const [joint, angle] of Object.entries(pose)) {
    const re = new RegExp(
      `(<g\\b[^>]*\\bid="${joint}"[^>]*data-pivot="([-\\d.]+)\\s+([-\\d.]+)"[^>]*)>`
    );
    out = out.replace(
      re,
      (_m, pre, cx, cy) => `${pre} transform="rotate(${angle.toFixed(2)} ${cx} ${cy})">`
    );
  }
  return out;
}

// Strip intrinsic width/height from the SVG root + any default #E5E5E5 Figma rect
// so the wrapping div can control final size via CSS.
function fit(svg: string): string {
  svg = svg.replace(/<rect[^/]*fill="#E5E5E5"[^/]*\/>/, "");
  svg = svg.replace(
    /<svg\b([^>]*?)>/,
    (_m, attrs) => {
      const cleaned = attrs
        .replace(/\s(width|height)="[^"]*"/g, "")
        .replace(/\s(style)="[^"]*"/g, "");
      return `<svg${cleaned} style="display:block;width:100%;height:auto">`;
    }
  );
  return svg;
}

// Character / prop SVG with joint rotations.
export const RiggedChar: React.FC<{
  src: string;
  pose?: Pose;
  width: number;
  height?: number;
  style?: React.CSSProperties;
}> = ({ src, pose, width, height, style }) => {
  const raw = useSvgText(src);
  if (!raw) return null;
  const posed = pose ? applyPose(raw, pose) : raw;
  const html = fit(posed);
  return (
    <div
      style={{ width, height: height ?? "auto", ...style }}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
};

// Full-bleed background SVG; strips the default #E5E5E5 placeholder rect.
export const RiggedBG: React.FC<{
  src: string;
  opacity?: number;
  style?: React.CSSProperties;
}> = ({ src, opacity = 1, style }) => {
  const raw = useSvgText(src);
  if (!raw) return null;
  const clean = fit(raw);
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        opacity,
        ...style,
      }}
      dangerouslySetInnerHTML={{ __html: clean }}
    />
  );
};
