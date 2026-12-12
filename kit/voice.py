"""Make narration + subtitle timing for one part.

Reads <part>/lines.txt (one spoken line per beat; "spoken || subtitle" when
the screen text should differ, e.g. say "two hundred okay", show "200 OK").
Writes into <part>/:
  narration.wav   all lines joined, GAP_S silence after each
  durations.json  seconds per line (gap included) -> one beat each
  subs.json       [start, end, text] subtitle chunks, drawn by the scene
  subtitles.srt   same subtitles for YouTube

Usage:
  python -m kit.voice <part dir> --voice af_heart [--speed 1.2]   # Kokoro voice name
  python -m kit.voice <part dir> --voice <model.onnx> [--speed 1.15]  # Piper model
  python -m kit.voice <part dir> --fake     # no model: silent audio, timing
                                            # guessed from word count (tests only)
"""
import argparse
import json
import wave
from pathlib import Path

GAP_S = 0.3          # silence after each line
MAX_WORDS = 7        # words per subtitle chunk
FAKE_WPS = 3.0       # words per second for --fake (Kokoro af_heart at 1.2)
RATE = 22050


def chunks(text):
    words = text.split()
    n = max(1, -(-len(words) // MAX_WORDS))
    size = -(-len(words) // n)
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)]


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def read_lines(part):
    rows = [x.strip() for x in (part / "lines.txt").read_text().splitlines() if x.strip()]
    spoken = [r.split("||")[0].strip() for r in rows]
    shown = [(r.split("||")[1] if "||" in r else r.split("||")[0]).strip() for r in rows]
    return spoken, shown


def synth_kokoro(spoken, voice, speed, out_dir):
    """Kokoro-82M (Apache 2.0). Voice names: af_heart, bf_emma, ... Yields 24 kHz mono."""
    import numpy as np
    from kokoro import KPipeline
    pipe = KPipeline(lang_code=voice[0])   # 'a' = American, 'b' = British
    for i, text in enumerate(spoken):
        audio = np.concatenate([a.numpy() for _, _, a in pipe(text, voice=voice, speed=speed)])
        pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
        path = out_dir / f"line_{i:02d}.wav"
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(pcm)
        yield pcm, (1, 2, 24000)


def synth(spoken, voice_path, speed, out_dir):
    """Yield (pcm bytes, wav params) per line."""
    if not str(voice_path).endswith(".onnx"):
        yield from synth_kokoro(spoken, str(voice_path), speed, out_dir)
        return
    try:
        from piper_tts import PiperVoice
        from piper_tts.config import SynthesisConfig
    except ImportError:
        from piper import PiperVoice
        from piper.config import SynthesisConfig
    voice = PiperVoice.load(str(voice_path))
    cfg = SynthesisConfig(length_scale=1.0 / speed)
    for i, text in enumerate(spoken):
        path = out_dir / f"line_{i:02d}.wav"
        with wave.open(str(path), "wb") as wf:
            voice.synthesize_wav(text, wf, syn_config=cfg)
        with wave.open(str(path), "rb") as wf:
            yield wf.readframes(wf.getnframes()), wf.getparams()


def fake(spoken):
    for text in spoken:
        secs = max(1.0, len(text.split()) / FAKE_WPS)
        yield b"\x00\x00" * int(secs * RATE), (1, 2, RATE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", type=Path)
    ap.add_argument("--voice", help="Kokoro voice name (af_heart) or Piper .onnx path")
    ap.add_argument("--speed", type=float, default=1.15)
    ap.add_argument("--fake", action="store_true")
    a = ap.parse_args()
    part = a.part
    spoken, shown = read_lines(part)
    out_dir = part / "audio"
    out_dir.mkdir(exist_ok=True)
    gen = fake(spoken) if a.fake else synth(spoken, a.voice, a.speed, out_dir)

    durations, subs, pcm_all = [], [], []
    nch = sw = rate = None
    t0 = 0.0
    for i, (frames, params) in enumerate(gen):
        nch, sw, rate = params[0], params[1], params[2]
        bps = rate * sw * nch
        speech = len(frames) / bps
        gap = b"\x00" * (int(GAP_S * rate) * sw * nch)
        pcm_all.append(frames + gap)
        total = len(frames + gap) / bps
        durations.append(round(total, 3))
        parts = chunks(shown[i])
        weights = [len(p) for p in parts]
        t = t0
        for p, w in zip(parts, weights):
            d = speech * w / sum(weights)
            subs.append([round(t, 3), round(t + d, 3), p])
            t += d
        subs[-1][1] = round(t0 + total, 3)
        t0 += total
        print(f"line {i:02d}: {total:5.2f}s  {spoken[i][:60]}")

    with wave.open(str(part / "narration.wav"), "wb") as wf:
        wf.setnchannels(nch)
        wf.setsampwidth(sw)
        wf.setframerate(rate)
        wf.writeframes(b"".join(pcm_all))
    (part / "durations.json").write_text(json.dumps(durations))
    (part / "subs.json").write_text(json.dumps(subs, indent=0))
    srt = [f"{i}\n{srt_time(s)} --> {srt_time(e)}\n{txt}\n" for i, (s, e, txt) in enumerate(subs, 1)]
    (part / "subtitles.srt").write_text("\n".join(srt))
    print(f"total: {sum(durations):.1f}s, {len(subs)} subtitle chunks")


if __name__ == "__main__":
    main()
