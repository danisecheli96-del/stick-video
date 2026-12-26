import React from 'react';
import {Composition} from 'remotion';
import {Episode, Video} from './Video';
import ep from './episode.json';

const episode = ep as unknown as Episode;

export const Root: React.FC = () => (
  <Composition
    id="StickVideo"
    component={Video}
    durationInFrames={Math.max(1, episode.total)}
    fps={episode.fps}
    width={episode.width}
    height={episode.height}
    defaultProps={{ep: episode}}
  />
);
