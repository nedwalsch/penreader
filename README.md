# PenReader

PenReader reconstructs and reads handwriting from a video of the pen moving.
You load a clip, mark two points on the pen, and it tracks the pen, rebuilds the ink and reads the word.
Everything runs in your browser. The video is never uploaded.

**Live demo:** https://maxintel.org/penreader/

No clip handy? Press **Try a sample clip**: it loads a 4-second clip of the word "why" with the pen already marked.

This is a demo, not a finished product. It works best on short printed words, filmed steadily at 60 fps.
Cursive and writers it has not seen are much harder.

## How it works

1. **Track the pen.** Two modes:
   - *Patch mode* follows the part of the pen between the two points you mark and projects where the tip is.
     The tip can be out of sight, for example below a "hide line".
   - *Direct nib mode* finds the dark nib itself in every frame, with subpixel accuracy.
     The idea is from Munich and Perona, "Visual input for pen-based computers" (PAMI 2002).
2. **Find the pen lifts.** It uses the scratch sound. With no usable sound, a small model guesses the lifts from the pen's motion.
3. **Draw and read the ink.** A small BiGRU-CTC handwriting model (int8, in the browser) reads the trace against a 9,730-word list.
   Chrome's built-in AI (Gemini Nano) gives a second opinion when available.
4. **Read only the parts you need.** For a long clip, set one or more parts with *Start part here* and *End part here*,
   and mark the pen once inside each part. Everything else is skipped.
5. **Fix it by hand if needed.**
   - Sliders for rotation, slant, lever and smoothing.
   - A pen-lift timeline you can paint on.
   - "Try variations", which draws the trace many ways and ranks them.
   - Optional: send the drawn ink to a large model with your own OpenAI key.

### Pen lifts from the ink

If the pen leaves ink and nothing is hidden below a hide-line, PenReader notes when fresh ink appears under the tip.
The pen counts as down only while new ink is being laid, so moving back to cross a t or dot an i between words is no longer drawn as ink.
For dry pens or hidden tips it falls back to the sound.
With no sound and no visible ink, PenReader keeps the trace as one line and cuts it only where the tip jumps far off the line of writing.
The older motion-based guesser is still in the pen lifts menu.

### Fast reading

For MP4 and MOV files (H.264, HEVC, VP9 or AV1) and WebM files (VP8, VP9, AV1 or H.264), PenReader decodes the video straight through with the browser's WebCodecs
decoder instead of seeking to every frame. On an 8-second 720p clip at 60 fps, tracking went from 135 seconds to 12 seconds,
with the same result. Other formats, older browsers and the backward pass after a mid-clip mark use the old frame-by-frame seek.

## How well it works (honest numbers)

Test set: 23 short printed words by one writer, filmed at 60 fps with sound.

| Setup | Read exactly |
|---|---|
| Pen tip visible (direct nib mode) | 16 of 23 |
| Pen tip hidden (patch mode, only the upper pen visible) | 7 of 23 |
| Tip visible, best of the "Try variations" drawings | 18 of 23 |

What we learned along the way:
- In a blind test on 12 of the hidden-tip clips, GPT-6.3 Astra (ChatGPT, Extra High effort) read all 12. PenReader read 6.
  When asked, Astra said it tracked the pen with code, but set the pen lifts, rotation and slant by hand, and read the traces by looking at them.
- Several things did not help: MediaPipe hand landmarks, TrOCR on the drawn traces, retraining on synthetic noisy traces, per-writer calibration and two-point tracking.

## Run it yourself

Open `index.html` from a local web server (for example `python3 -m http.server`) in Chrome or Edge.
Keep `penreader_weights.js` and `mp4box.all.min.js` in the same folder.

## Files

- `index.html`: the whole app (tracking, pen lifts, reader, UI).
- `penreader_weights.js`: reader weights (**CC BY-NC 4.0**, see below).
- `mp4box.all.min.js`: [mp4box.js](https://github.com/gpac/mp4box.js) 0.5.2 by GPAC, used to read MP4/MOV files for fast decoding (BSD-3-Clause).
- `extract_words.py`, `train_ctc.py`, `export_js.py`: build word samples from BRUSH, train the reader, export int8 weights for the browser.
- `evalread.js`, `evaldirect.js`: headless (Playwright) test harnesses.
- `samples/unwritten-why.webm`: the sample clip, unchanged from the Unwritten Benchmark (see below).

## Licenses and credits

- Code: MIT (`LICENSE`).
- Reader weights: CC BY-NC 4.0 (`LICENSE-WEIGHTS.md`). The model was trained on the [BRUSH dataset](https://dsd.cs.brown.edu/) (Kotani et al., ECCV 2020), which is for non-commercial use only.
  Please cite their work if you use the weights.
- mp4box.js: BSD-3-Clause, Copyright (c) 2012 Telecom ParisTech/TSI/MM/GPAC, Cyril Concolato.
- Sample clip: the word "why" from the [Unwritten Benchmark](https://riri-y.github.io/unwritten-benchmark/) (Yadav et al., CVPR 2026 Findings), MIT license per its [Hugging Face page](https://huggingface.co/datasets/RiRi-y/unwritten-benchmark). Please cite their paper if you use it.
- Word list: derived from [google-10000-english](https://github.com/first20hours/google-10000-english) by Josh Kaufman, from the Google Web Trillion Word Corpus (LDC). Educational and research use.

Made by [Max Intel](https://maxintel.org/), a free OSINT and privacy site.
