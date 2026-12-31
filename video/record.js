// record.js: the recording robot for the demo video.
// What goes in:  the app running on http://localhost:8599 and video/out/captions/scenes.json
//                (made by make_captions.py: the length of every scene and the time of every caption).
// What comes out: video/out/frames/ (the screen recording, one picture each time the screen
//                 changes, with its time in frames.json) and video/out/timeline.json (when each
//                 scene started, so build.js can put the voice in the right place).
// Run it from the video folder:  node record.js
// Each scene does its clicks at the moment its caption is shown, then waits until the last
// caption of that scene has been on screen long enough to read.

const fs = require('fs');
const path = require('path');
const { chromium } = require(path.join(__dirname, 'tools', 'node_modules', 'playwright'));

const APP = 'http://localhost:8599/';
const OUT = path.join(__dirname, 'out');
const scenes = JSON.parse(fs.readFileSync(path.join(OUT, 'captions', 'scenes.json'), 'utf8'));
const SCENE = Object.fromEntries(scenes.map(s => [s.name, s]));
const GAP_MS = 300;          // a short pause after each scene

let page;
let videoStart;
const timeline = [];

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const seconds = () => (Date.now() - videoStart) / 1000;

// ---------- The cards (title, idea, end) are drawn on top of the app ----------

// cardsMarkup: reads cards.html and gives back its style and its cards, ready to draw on top.
function cardsMarkup() {
  const html = fs.readFileSync(path.join(__dirname, 'cards.html'), 'utf8');
  const logo = 'data:image/svg+xml;base64,' +
    fs.readFileSync(path.join(__dirname, '..', 'logo.svg')).toString('base64');
  const style = html.match(/<style>([\s\S]*?)<\/style>/)[1].replace(':root', ':host');
  const stage = html.match(/<div class="stage">[\s\S]*<\/div>\s*<\/div>\s*(?=<script>)/)[0];
  return `<style>${style}</style>${stage.replaceAll('../logo.svg', logo)}`;
}

// showCard: draws one card (title, idea or end) over the whole screen, with a fade.
async function showCard(name) {
  await page.evaluate(([markup, name]) => {
    let layer = document.getElementById('video-card');
    if (!layer) {
      layer = document.createElement('div');
      layer.id = 'video-card';
      layer.style.cssText = 'position:fixed;inset:0;z-index:2147483000;transition:opacity .8s;opacity:0';
      layer.attachShadow({ mode: 'open' });
      document.body.appendChild(layer);
    }
    layer.shadowRoot.innerHTML = markup;
    const pointer = document.getElementById('video-pointer');
    if (pointer) pointer.style.visibility = 'hidden';          // no pointer on a card
    layer.shadowRoot.getElementById(name).hidden = false;
    requestAnimationFrame(() => { layer.style.opacity = '1'; });
  }, [cardsMarkup(), name]);
}

// revealOnCard: shows a hidden part of the idea card (m1, m2 or note).
async function revealOnCard(id) {
  await page.evaluate(id => {
    document.getElementById('video-card').shadowRoot.getElementById(id).classList.add('show');
  }, id);
}

// hideCard: fades the card away, so the app shows again.
async function hideCard() {
  await page.evaluate(() => {
    const layer = document.getElementById('video-card');
    layer.style.opacity = '0';
    setTimeout(() => layer.remove(), 900);
    const pointer = document.getElementById('video-pointer');
    if (pointer) pointer.style.visibility = '';
  });
}

// ---------- A visible mouse pointer (a normal recording does not show it) ----------

const POINTER_SCRIPT = `
  window.addEventListener('DOMContentLoaded', () => {
    const dot = document.createElement('div');
    dot.id = 'video-pointer';
    dot.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M4 2 L4 19 L8.5 14.8 L11.6 21.5 L14.4 20.2 L11.4 13.6 L17.5 13.4 Z" fill="#fff" stroke="#3d1f2b" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    dot.style.cssText = 'position:fixed;left:-50px;top:-50px;z-index:2147483647;pointer-events:none;transition:transform .12s';
    document.documentElement.appendChild(dot);
    document.addEventListener('mousemove', e => { dot.style.left = e.clientX - 4 + 'px'; dot.style.top = e.clientY - 2 + 'px'; }, true);
    document.addEventListener('mousedown', e => {
      dot.style.transform = 'scale(.85)';
      const ring = document.createElement('div');
      ring.style.cssText = 'position:fixed;z-index:2147483646;pointer-events:none;width:36px;height:36px;border-radius:50%;border:3px solid #c2306a;left:' + (e.clientX - 18) + 'px;top:' + (e.clientY - 18) + 'px;transition:all .5s;opacity:.9';
      document.documentElement.appendChild(ring);
      requestAnimationFrame(() => { ring.style.transform = 'scale(1.8)'; ring.style.opacity = '0'; });
      setTimeout(() => ring.remove(), 600);
    }, true);
    document.addEventListener('mouseup', () => { dot.style.transform = ''; }, true);
  });`;

let mouse = { x: 640, y: 360 };

// moveTo: glides the pointer to a point.
async function moveTo(x, y, ms = 450) {
  const steps = Math.max(8, Math.round(ms / 16));
  await page.mouse.move(x, y, { steps });
  mouse = { x, y };
}

// pointAt: glides the pointer to the middle of an element (found by its text or a locator).
async function pointAt(target, { dx = 0, dy = 0, ms = 450 } = {}) {
  const locator = typeof target === 'string' ? page.getByText(target, { exact: false }).first() : target;
  await locator.waitFor({ state: 'visible', timeout: 15000 });
  const box = await locator.boundingBox();
  await moveTo(box.x + Math.min(box.width / 2, 120) + dx, box.y + box.height / 2 + dy, ms);
}

// clickOn: points at an element and clicks it.
async function clickOn(target, options = {}) {
  await pointAt(target, options);
  await sleep(150);
  await page.mouse.down();
  await sleep(80);
  await page.mouse.up();
}

// typeText: types like a person.
async function typeText(text) {
  await page.keyboard.type(text, { delay: 30 });
}

// ---------- Smooth scrolling ----------

// scrollBy: scrolls the page down (or up, with a negative number) little by little.
async function scrollBy(pixels, ms = 900) {
  if (mouse.x < 260) await moveTo(760, 420, 300);     // the wheel must be over the page, not the menu
  const steps = Math.max(1, Math.round(ms / 16));
  for (let i = 0; i < steps; i++) {
    await page.mouse.wheel(0, pixels / steps);
    await sleep(16);
  }
  await sleep(250);
}

// scrollToText: scrolls until the element with this text is near the top of the screen.
async function scrollToText(text, top = 70, ms = 900) {
  const locator = page.getByText(text, { exact: false }).first();
  await locator.waitFor({ state: 'attached', timeout: 15000 });
  const box = await locator.boundingBox();
  await scrollBy(box.y - top, ms);
}

// ---------- The app ----------

// search: types a question in the search box and clicks Search.
async function search(text) {
  const box = page.getByPlaceholder('Type your question here');
  await clickOn(box, { ms: 500 });
  await page.keyboard.press('Control+A');
  await page.keyboard.press('Backspace');
  if (text) await typeText(text);
  await sleep(200);
  await clickOn(page.getByRole('button', { name: 'Search', exact: true }), { ms: 450 });
}

// openPage: clicks a page in the side panel and waits until the page has loaded.
async function openPage(name, waitText) {
  await clickOn(page.getByRole('link', { name, exact: true }), { ms: 700 });
  const clicked = Date.now();
  if (waitText) await page.getByText(waitText, { exact: false }).first().waitFor({ timeout: 20000 });
  console.log(`  page ${name} took ${((Date.now() - clicked) / 1000).toFixed(1)} s to show`);
  await sleep(500);
}

// ---------- Scenes ----------

// scene: runs one scene. "at(i)" waits until caption i of this scene is shown.
async function scene(name, actions) {
  const info = SCENE[name];
  const start = Date.now();
  timeline.push({ name, start: seconds() });
  const at = async (line, extraMs = 0) => {
    const when = start + info.lines[line][0] * 1000 + extraMs;
    const late = Date.now() - when;
    if (late > 600) console.log(`  scene ${name}: caption ${line} is ${(late / 1000).toFixed(1)} s late`);
    if (late < 0) await sleep(-late);
  };
  await actions(at);
  const rest = start + info.length * 1000 + GAP_MS - Date.now();
  if (rest < 0) console.log(`  scene ${name}: the clicks took ${(-rest / 1000).toFixed(1)} s longer than the captions`);
  else await sleep(rest);
  console.log(`${name.padEnd(11)} done at ${seconds().toFixed(1)} s`);
}

async function main() {
  const browser = await chromium.launch({ channel: 'msedge', args: ['--force-device-scale-factor=1.5'] });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    deviceScaleFactor: 1.5,                                    // sharp text in a 1920 x 1080 video
  });
  await context.addInitScript(POINTER_SCRIPT);

  // Warm-up (not recorded): the first login and the first search build the index, which is slow.
  const warmUp = await (await browser.newContext()).newPage();
  await warmUp.goto(APP, { waitUntil: 'networkidle' });
  await warmUp.getByRole('button', { name: 'Continue as guest' }).click({ timeout: 60000 });
  await warmUp.getByPlaceholder('Type your question here').fill('How can I lose weight fast?', { timeout: 60000 });
  await warmUp.getByRole('button', { name: 'Search', exact: true }).click();
  await warmUp.getByText('Yes, we found a duplicate').waitFor({ timeout: 60000 });
  await warmUp.context().close();
  console.log('Warm-up done');

  page = await context.newPage();
  videoStart = Date.now();

  // The screen recording: the browser sends a picture each time the screen changes.
  const frameDir = path.join(OUT, 'frames');
  fs.rmSync(frameDir, { recursive: true, force: true });
  fs.mkdirSync(frameDir, { recursive: true });
  const frames = [];
  const cdp = await context.newCDPSession(page);
  cdp.on('Page.screencastFrame', frame => {
    const file = `f${String(frames.length).padStart(5, '0')}.jpg`;
    frames.push({ file, t: frame.metadata.timestamp - videoStart / 1000 });
    fs.writeFile(path.join(frameDir, file), Buffer.from(frame.data, 'base64'), () => {});
    cdp.send('Page.screencastFrameAck', { sessionId: frame.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 1920, maxHeight: 1080 });

  // Get ready (this part is cut from the video): open the app and cover it with the title card.
  await page.goto(APP, { waitUntil: 'networkidle' });
  await page.getByRole('button', { name: 'Continue as guest' }).waitFor({ timeout: 60000 });
  await showCard('title');
  await sleep(600);

  await scene('title', async () => {});

  await scene('idea', async at => {
    await showCard('idea');
    await at(1); await revealOnCard('note');
    await at(2); await revealOnCard('m1');
    await at(3); await revealOnCard('m2');
  });

  await scene('team', async at => {
    await showCard('team');
    await sleep(700); await revealOnCard('p1');
    await at(1); await revealOnCard('p2');
    await sleep(1500); await revealOnCard('shared');
  });

  await scene('login', async at => {
    await hideCard();
    await at(0, 1000); await clickOn(page.getByRole('button', { name: 'Continue as guest' }), { ms: 700 });
    await page.getByPlaceholder('Type your question here').waitFor({ timeout: 30000 });
  });

  await scene('search', async at => {
    await search('How can I lose weight fast?');
    await page.getByText('Yes, we found a duplicate').waitFor({ timeout: 30000 });
    await at(1); await pointAt('Best match', { dy: 30, dx: 60 });
    await at(1, 1800); await pointAt(page.locator('text=0.919').first());
    await at(2); await pointAt('needs 0.40', { dy: -45, dx: 25 });
    await at(3); await pointAt('same word');
    await at(3, 2000); await pointAt('different word');
    await at(4); await scrollToText('More matches', 60, 900);
    await pointAt('How can I lose weight ?');
  });

  await scene('trigrams', async at => {
    await scrollToText('questions to the answer', 60, 900);
    await at(1); await clickOn('Show all pieces and the overlap calculation');
    await sleep(500); await pointAt('Your question was cut into');
    await at(2); await pointAt(page.getByText('33,402', { exact: true }));
    await at(2, 2200); await pointAt(page.getByText('500', { exact: true }).first());
    await at(3); await scrollToText('Evidence: which pieces are shared?', 60, 1000);
    await pointAt('Overlap = 2 x');
  });

  await scene('tfidf', async at => {
    await scrollToText('Why this score?', 60, 1000);
    await at(0, 1500); await clickOn('Show all scores and word weights');
    await at(1); await scrollToText('Evidence: which words are shared', 60, 1000);
    await pointAt('Evidence: which words are shared', { dy: 125, dx: -60 });   // the row "fast"
    await at(2); await pointAt('Final score = 0.3', { dx: 40 });
    await at(3); await pointAt('Final score = 0.3', { dx: 160, ms: 900 });
    await at(4); await pointAt('is at or above the threshold');
  });

  await scene('compare', async at => {
    await openPage('Compare', 'closer to yours');
    await scrollToText('closer to yours', 12, 800);
    await at(1); await pointAt(page.getByText('0.615', { exact: true }).first());
    await at(2); await pointAt(page.getByText('0.513', { exact: true }).first());
    await at(3); await pointAt(page.getByText('Shared pieces').first(), { dx: 110 });
    await at(3, 2800); await pointAt(page.getByText('Shared pieces').last(), { dx: 110 });
  });

  await scene('steps', async at => {
    await openPage('Step by step', 'Clean the words');
    await pointAt('Clean the words');
    await at(1); await scrollToText('Find candidates', 60, 900);
    await at(1, 2000); await pointAt('Give every word a weight');
    await at(2); await scrollToText('Compare with the best match', 60, 900);
    await at(2, 1300); await scrollToText('Mix and decide', 80, 700);
    await pointAt('reaches 0.40');
  });

  await scene('edge', async at => {
    await openPage('Search', 'Has your question been asked before?');
    await at(1); await search('');
    await sleep(1300); await search('???');
    await sleep(1300); await search('hi');
    await at(2); await search('xqzvk plorft');
    await page.getByText('None of your words').waitFor({ timeout: 20000 });
    await pointAt('None of your words');
  });

  await scene('spelling', async at => {
    await clickOn(page.getByRole('button', { name: 'How can I lose weihgt fastt?' }));
    await page.getByRole('button', { name: /Did you mean/ }).waitFor({ timeout: 30000 });
    await scrollBy(190, 600);                               // show the ring with the score
    await pointAt(page.locator('text=0.745').first());
    await at(1); await clickOn(page.getByRole('button', { name: /Did you mean/ }));
    await page.locator('text=0.919').first().waitFor({ timeout: 30000 });
    await sleep(300); await pointAt(page.locator('text=0.919').first());
  });

  await scene('history', async at => {
    await openPage('History', 'The questions you searched before');
    await pointAt('How can I lose weight fast?');
    await at(0, 3500); await pointAt(page.getByText('Duplicate', { exact: true }).first());
  });

  await scene('evaluation', async at => {
    await openPage('Evaluation', 'F1 score on 56 unseen test cases');
    await pointAt('F1 score on 56 unseen test cases');
    await at(1); await pointAt('Exact match (baseline)', { dx: 450 });
    await at(2); await pointAt('TF-IDF + trigram (ours)', { dx: 450 });
    await at(2, 1800); await clickOn('Show precision and recall');
    await sleep(600); await scrollBy(220, 600);
    await at(3); await moveTo(760, 300);
  });

  await scene('end', async () => {
    await showCard('end');
  });

  await sleep(1000);                                     // keep the last card a little longer
  const endAt = seconds();
  await cdp.send('Page.stopScreencast');
  await sleep(1000);                                     // let the last pictures be written
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'frames.json'), JSON.stringify(frames));
  fs.writeFileSync(path.join(OUT, 'timeline.json'), JSON.stringify({ scenes: timeline, endAt }, null, 1));
  console.log(`Saved ${frames.length} pictures, frames.json and timeline.json (${endAt.toFixed(1)} s)`);
  console.log(`First picture at ${frames[0].t.toFixed(2)} s`);
}

main().catch(error => { console.error(error); process.exit(1); });
