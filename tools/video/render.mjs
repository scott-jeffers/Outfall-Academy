// Renderer for `outfall video`. Python writes a job file; this script records the narration and
// screenshots the slides, then Python mixes them into the MP4 with ffmpeg.
//
//   node render.mjs <job.json>
//
// job.json: { "voice": "af_heart", "lines": [{"say": "...", "wav": "/abs/0.wav"}],
//             "slides": [{"html": "/abs/0.html", "png": "/abs/0.png"}] }
//
// Voice: Kokoro-82M (open source, Apache 2.0) on the CPU at full precision, the same model, voice
// and clean-up as the YugeWeather forecast voice bank. Each clip is trimmed, evened out to the
// same loudness and given short fades, so clips sit back to back without bumps.
import { KokoroTTS } from 'kokoro-js'
import { chromium } from 'playwright'
import { readFile, writeFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

const job = JSON.parse(await readFile(process.argv[2], 'utf8'))

const TARGET_DB = -19 // speech loudness (RMS of voiced parts), dBFS
const db = (x) => 20 * Math.log10(Math.max(x, 1e-9))

function polish(x, rate) {
  const win = Math.round(rate * 0.01)
  const frames = []
  for (let i = 0; i + win <= x.length; i += win) {
    let s = 0
    for (let j = i; j < i + win; j++) s += x[j] * x[j]
    frames.push(Math.sqrt(s / win))
  }
  const loud = (r) => db(r) > -45
  let a = frames.findIndex(loud)
  let b = frames.length - 1 - [...frames].reverse().findIndex(loud)
  if (a < 0) (a = 0), (b = frames.length - 1)
  const start = Math.max(0, a * win - Math.round(rate * 0.03))
  const end = Math.min(x.length, (b + 1) * win + Math.round(rate * 0.06))
  const y = x.slice(start, end)
  const voiced = frames.slice(a, b + 1).filter((r) => db(r) > -40)
  const rms = Math.sqrt(voiced.reduce((s, r) => s + r * r, 0) / Math.max(1, voiced.length))
  const gain = 10 ** ((TARGET_DB - db(rms)) / 20)
  const knee = 0.7 // gentle limiter above about -3 dB so a loud syllable never clips
  for (let i = 0; i < y.length; i++) {
    const v = y[i] * gain
    const m = Math.abs(v)
    y[i] = m <= knee ? v : Math.sign(v) * (knee + (1 - knee) * Math.tanh((m - knee) / (1 - knee)) * 0.98)
  }
  const f = Math.round(rate * 0.01) // 10 ms fades
  for (let i = 0; i < f && i < y.length; i++) {
    y[i] *= i / f
    y[y.length - 1 - i] *= i / f
  }
  return y
}

function wav(pcmFloat, rate) {
  const pcm = new Int16Array(pcmFloat.length)
  for (let i = 0; i < pcm.length; i++) pcm[i] = Math.max(-32768, Math.min(32767, Math.round(pcmFloat[i] * 32767)))
  const head = Buffer.alloc(44)
  head.write('RIFF', 0); head.writeUInt32LE(36 + pcm.byteLength, 4); head.write('WAVE', 8); head.write('fmt ', 12)
  head.writeUInt32LE(16, 16); head.writeUInt16LE(1, 20); head.writeUInt16LE(1, 22); head.writeUInt32LE(rate, 24)
  head.writeUInt32LE(rate * 2, 28); head.writeUInt16LE(2, 32); head.writeUInt16LE(16, 34); head.write('data', 36); head.writeUInt32LE(pcm.byteLength, 40)
  return Buffer.concat([head, Buffer.from(pcm.buffer)])
}

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })
for (const s of job.slides) {
  await page.goto(pathToFileURL(s.html).href, { waitUntil: 'load' })
  await page.evaluate(() => document.fonts.ready)
  await page.screenshot({ path: s.png })
}
await browser.close()

const tts = await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX', { dtype: 'fp32', device: 'cpu' })
for (const l of job.lines) {
  const out = await tts.generate(l.say, { voice: job.voice, speed: 1 })
  await writeFile(l.wav, wav(polish(out.audio, out.sampling_rate), out.sampling_rate))
}
console.log(`rendered ${job.slides.length} slides and ${job.lines.length} lines`)
