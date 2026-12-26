// Render still frames without rendering the whole video. Used by check_frames.py.
//   node <skill>/scripts/stills.mjs <outDir> <frame> <frame> ...
// Runs from the video project folder and uses that project's Remotion install.
import {createRequire} from 'node:module';
import path from 'node:path';

const require = createRequire(path.join(process.cwd(), 'package.json'));
const {bundle} = require('@remotion/bundler');
const {renderStill, selectComposition} = require('@remotion/renderer');

const [outDir, ...frames] = process.argv.slice(2);
const serveUrl = await bundle({entryPoint: path.join(process.cwd(), 'src', 'index.ts')});
const composition = await selectComposition({serveUrl, id: 'StickVideo'});
for (const f of frames.map(Number)) {
  const output = path.join(outDir, `f${String(f).padStart(6, '0')}.png`);
  await renderStill({serveUrl, composition, frame: f, output, imageFormat: 'png'});
  console.log(output);
}
