import React from 'react';
import {Composition, staticFile} from 'remotion';
import {Main} from './Video';
import type {Timeline} from './types';

const empty: Timeline = {
  fps: 30,
  width: 1080,
  height: 1920,
  hook: '',
  catVideoDuration: 1,
  scenes: [],
};

export const Root: React.FC = () => {
  return (
    <Composition
      id="Reels"
      component={Main}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={30}
      defaultProps={{timeline: empty}}
      calculateMetadata={async () => {
        const timeline: Timeline = await fetch(staticFile('timeline.json')).then((r) => r.json());
        const frames = timeline.scenes.reduce(
          (sum, s) => sum + Math.round((s.type === 'arthur' ? s.to - s.from : s.dur) * timeline.fps),
          0,
        );
        return {
          durationInFrames: Math.max(1, frames),
          fps: timeline.fps,
          width: timeline.width,
          height: timeline.height,
          props: {timeline},
        };
      }}
    />
  );
};
