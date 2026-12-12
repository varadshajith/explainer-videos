"""Voice test: read voicetest/lines.txt with one engine, many voices.

Writes out/<engine>-<voice>.mp3 (all lines, 0.3 s gaps) and out/<engine>.json
with seconds of audio, seconds of compute and real-time factor per voice.

  python voicetest/run.py piper
  python voicetest/run.py kokoro
  python voicetest/run.py qwen-custom
  python voicetest/run.py qwen-design
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).parent
OUT = HERE / "out"
LINES = [x.strip() for x in (HERE / "lines.txt").read_text().splitlines() if x.strip()]
GAP_S = 0.3
SPEED = 1.4          # Varad liked the clips at 1.4x
RELAXED = (" Relaxed and conversational, slightly fast, words flow together naturally, "
           "no over-enunciation, no stressing every word.")

NARRATOR = ("A calm, warm male teacher in his thirties explaining a technical idea to a "
            "friend. Clear, natural pace, gentle emphasis on numbers, no drama.")


def piper():
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    voice = PiperVoice.load(str(Path.home() / "piper/en_GB-cori-medium.onnx"))
    cfg = SynthesisConfig(length_scale=1 / 1.15)

    def say(text):
        chunks = list(voice.synthesize(text, syn_config=cfg))
        return np.concatenate([c.audio_float_array for c in chunks]), chunks[0].sample_rate

    yield "cori-1.15", say


def kokoro():
    from kokoro import KPipeline
    pipes = {"a": KPipeline(lang_code="a"), "b": KPipeline(lang_code="b")}
    for v in ["af_heart", "af_bella", "bf_emma", "bf_isabella", "bf_alice", "bf_lily"]:
        p = pipes[v[0]]

        def say(text, p=p, v=v):
            parts = [audio.numpy() for _, _, audio in p(text, voice=v, speed=SPEED)]
            return np.concatenate(parts), 24000

        yield f"{v}-{SPEED}", say


def _qwen(name):
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(4)
    return Qwen3TTSModel.from_pretrained(name, device_map="cpu", dtype=torch.float32,
                                         attn_implementation="sdpa")


def qwen_custom():
    m = _qwen("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
    for spk in ["Serena", "Vivian"]:
        def say(text, spk=spk):
            wavs, sr = m.generate_custom_voice(text=text, language="English", speaker=spk,
                                               instruct="Speak natural English like a calm teacher explaining an idea." + RELAXED)
            return np.asarray(wavs[0], dtype=np.float32), sr

        yield spk, say


FEMALE = {
    "british-f": ("A classy young British woman, native southern English accent, smooth and "
                  "warm, explaining a technical idea to a friend with quiet confidence."),
    "teacher-f": ("A warm, friendly young woman in her twenties explaining a technical idea "
                  "to a friend, light smile in the voice."),
    "narrator-f": ("A confident female documentary narrator with a smooth, rich mid-range "
                   "voice, engaging but not theatrical."),
}


def qwen_design():
    m = _qwen("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign")
    for name, desc in FEMALE.items():
        def say(text, desc=desc):
            wavs, sr = m.generate_voice_design(text=text, language="English", instruct=desc + RELAXED)
            return np.asarray(wavs[0], dtype=np.float32), sr

        yield name, say


ENGINES = {"piper": piper, "kokoro": kokoro, "qwen-custom": qwen_custom, "qwen-design": qwen_design}


def main():
    engine = sys.argv[1]
    OUT.mkdir(exist_ok=True)
    report = {}
    t_load = time.time()
    for voice, say in ENGINES[engine]():
        load_s = time.time() - t_load
        t0 = time.time()
        clips, sr = [], None
        for text in LINES:
            audio, sr = say(text)
            clips += [audio.astype(np.float32), np.zeros(int(GAP_S * sr), np.float32)]
        compute_s = time.time() - t0
        audio = np.concatenate(clips)
        audio_s = len(audio) / sr / (SPEED if engine.startswith("qwen") else 1)
        wav = OUT / f"{engine}-{voice}.wav"
        sf.write(wav, audio, sr)
        tempo = [] if engine in ("kokoro", "piper") else ["-af", f"atempo={SPEED}"]
        mp3 = wav.with_suffix(".mp3") if not tempo else wav.with_name(f"{wav.stem}-{SPEED}.mp3")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), *tempo,
                        "-b:a", "128k", str(mp3)], check=True)
        wav.unlink()
        report[voice] = {"audio_s": round(audio_s, 1), "compute_s": round(compute_s, 1),
                         "load_s": round(load_s, 1), "rtf": round(compute_s / audio_s, 2),
                         "per_4min_part_min": round(compute_s / audio_s * 4, 1)}
        print(engine, voice, report[voice], flush=True)
        t_load = time.time()
    (OUT / f"{engine}.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
