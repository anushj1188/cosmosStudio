import { Composition, staticFile } from "remotion";
import { GitaShort } from "./GitaShort";
import { SubscribeCTA } from "./SubscribeCTA";
import type { Recipe } from "./recipe";

// One import block per verse. New verse = drop files, add a block here.
import recipe0101  from "../public/recipes/bg-01-01.json";
import timings0101 from "../public/bg-01-01/timings.json";
import recipe0102  from "../public/recipes/bg-01-02.json";
import timings0102 from "../public/bg-01-02/timings.json";

import recipe0103  from "../public/recipes/bg-01-03.json";
import timings0103 from "../public/bg-01-03/timings.json";
const FPS = 30;

type Entry = {
  id: string;
  recipe: Recipe;
  timings: { duration: number; words: { word: string; start: number; end: number }[] };
  audio: string;
};

const verses: Entry[] = [
  { id: "Bg0101", recipe: recipe0101 as unknown as Recipe, timings: timings0101, audio: "bg-01-01/voice.wav" },
  { id: "Bg0102", recipe: recipe0102 as unknown as Recipe, timings: timings0102, audio: "bg-01-02/voice.wav" },
  { id: "Bg0103", recipe: recipe0103 as unknown as Recipe, timings: timings0103, audio: "bg-01-03/voice.wav" },

];

export const Root = () => (
  <>
    {verses.map((v) => (
      <Composition
        key={v.id}
        id={v.id}
        component={GitaShort}
        durationInFrames={Math.ceil(v.timings.duration * FPS) + 15}
        fps={FPS}
        width={720}
        height={1280}
        defaultProps={{
          recipe: v.recipe,
          timings: v.timings,
          audioSrc: staticFile(v.audio),
        }}
      />
    ))}
    <Composition
      id="SubscribeCTA"
      component={SubscribeCTA}
      durationInFrames={180}
      fps={FPS}
      width={720}
      height={1280}
    />
  </>
);
