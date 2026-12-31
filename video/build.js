// build.js: joins the screen recording and the captions into one MP4 video (no sound).
// What goes in:  video/out/frames/, frames.json and timeline.json (from record.js),
//                video/out/captions/scenes.json (from make_captions.py).
// What comes out: video/out/demo.mp4 (captions drawn on the video) and video/out/demo.srt
//                 (the same captions as a separate file, for YouTube or Google Drive).
// Run it from the video folder:  node build.js

const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const FFMPEG = require(path.join(__dirname, 'tools', 'node_modules', 'ffmpeg-static'));

const OUT = path.join(__dirname, 'out');
const scenes = JSON.parse(fs.readFileSync(path.join(OUT, 'captions', 'scenes.json'), 'utf8'));
const { scenes: timeline, endAt } = JSON.parse(fs.readFileSync(path.join(OUT, 'timeline.json'), 'utf8'));


// clock: 75.5 -> "0:01:15.50" (subtitle time for .ass) or "00:01:15,500" (for .srt).
function clock(t, srt = false) {
  const h = Math.floor(t / 3600), m = Math.floor(t / 60) % 60, s = t % 60;
  if (srt) {
    const ms = Math.round((s - Math.floor(s)) * 1000);
    return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(Math.floor(s)).padStart(2, '0')},${String(ms).padStart(3, '0')}`;
  }
  return `${h}:${String(m).padStart(2, '0')}:${s.toFixed(2).padStart(5, '0')}`;
}

const cutStart = timeline[0].start - 0.2;          // cut the loading part before the title
const sceneStart = name => timeline.find(s => s.name === name).start - cutStart;
const totalLength = endAt - cutStart;
console.log(`Cutting the first ${cutStart.toFixed(2)} s (loading the app)`);

// 0. The pictures: each one stays on screen until the next one. A list file tells ffmpeg how long.
const frames = JSON.parse(fs.readFileSync(path.join(OUT, 'frames.json'), 'utf8'))
  .map(f => ({ file: f.file, t: f.t - cutStart }));
let first = frames.findIndex(f => f.t > 0) - 1;            // the picture on screen at the cut
if (first < 0) first = 0;
const shown = frames.slice(first);
shown[0] = { ...shown[0], t: 0 };
const list = shown.map((f, i) => {
  const until = i + 1 < shown.length ? shown[i + 1].t : totalLength;
  return `file 'frames/${f.file}'\nduration ${Math.max(0.001, until - f.t).toFixed(4)}`;
});
list.push(`file 'frames/${shown[shown.length - 1].file}'`);
fs.writeFileSync(path.join(OUT, 'frames.txt'), list.join('\n') + '\n');

// 1. The captions: each one moved to the time its scene starts in the video.
const cues = [];
for (const scene of scenes) {
  for (const [start, end, text] of scene.lines) {
    cues.push({ start: sceneStart(scene.name) + start, end: sceneStart(scene.name) + end - 0.05, text });
  }
}
fs.writeFileSync(path.join(OUT, 'demo.srt'),
  cues.map((c, i) => `${i + 1}\n${clock(c.start, true)} --> ${clock(c.end, true)}\n${c.text}\n`).join('\n'));
const ass = `[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Segoe UI,44,&H00FFFFFF,&H00FFFFFF,&H00201028,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,160,160,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
${cues.map(c => `Dialogue: 0,${clock(c.start)},${clock(c.end)},Default,,0,0,0,,${c.text}`).join('\n')}
`;
fs.writeFileSync(path.join(OUT, 'subs.ass'), ass);

const inputs = ['-f', 'concat', '-safe', '0', '-i', 'frames.txt'];

// 2. Join everything. The screen is made a little smaller (85%), so the captions get their
//    own dark band at the bottom and never hide a number on the screen.
const SCREEN_W = 1632, SCREEN_H = 918, BAND_COLOUR = '0x2b1520';
const args = [
  '-y', '-loglevel', 'error', ...inputs,
  '-filter_complex', `[0:v]scale=${SCREEN_W}:${SCREEN_H}:flags=lanczos,pad=1920:1080:${(1920 - SCREEN_W) / 2}:14:color=${BAND_COLOUR},fps=30,ass=subs.ass,format=yuv420p[video]`,
  '-map', '[video]', '-t', totalLength.toFixed(3),
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-movflags', '+faststart',
  'demo.mp4',
];
execFileSync(FFMPEG, args, { cwd: OUT, stdio: 'inherit' });
console.log(`Made ${path.join(OUT, 'demo.mp4')} (${totalLength.toFixed(1)} s) and demo.srt`);
