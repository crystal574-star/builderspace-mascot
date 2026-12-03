"""Generate Chinese and English listening samples and report local TTS latency."""

import argparse
import os
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter


TRIAL_DIR = Path(__file__).resolve().parents[1] / "local" / "voice-trial"
MODEL = "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit"
LINES = (
    ("zh", "Chinese", "今天我学会了一句新的话。你还想教我什么？"),
    ("en", "English", "I learned a new phrase today. What else can you teach me?"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, help="Reference recording, e.g. M4A or WAV")
    parser.add_argument("transcript", help="Exact words spoken in the reference recording")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--rounds", type=int, default=2)
    args = parser.parse_args()
    if not args.recording.is_file() or not args.transcript.strip() or args.rounds < 1:
        parser.error("Provide an existing recording, a transcript, and at least one round.")

    os.environ.setdefault("HF_HOME", str(TRIAL_DIR / "hf"))
    os.environ["HF_HUB_OFFLINE"] = "1"
    import mlx.core as mx
    import numpy as np
    from mlx_audio.audio_io import write
    from mlx_audio.tts.utils import load_model

    with tempfile.TemporaryDirectory(prefix="samples-", dir=TRIAL_DIR) as folder:
        reference = Path(folder) / "reference.wav"
        subprocess.run(
            [
                "afconvert", "-f", "WAVE", "-d", "LEI16@24000", "-c", "1",
                str(args.recording.resolve()), str(reference),
            ],
            check=True,
        )
        started = perf_counter()
        model = load_model(args.model)
        print(f"Model load: {perf_counter() - started:.2f} s", flush=True)

        output = Path(tempfile.mkdtemp(prefix="试听-", dir=TRIAL_DIR))
        print(f"Audio: {output}", flush=True)
        for round_number in range(1, args.rounds + 1):
            for label, language, line in LINES:
                started = perf_counter()
                audio_parts = []
                for result in model.generate(
                    line,
                    lang_code=language,
                    ref_audio=str(reference),
                    ref_text=args.transcript,
                    max_tokens=200,
                ):
                    mx.eval(result.audio)
                    audio_parts.append(np.asarray(result.audio))
                if not audio_parts:
                    raise RuntimeError(f"No audio generated for {language}")
                audio = np.concatenate(audio_parts)
                path = output / f"{label}-{round_number}.wav"
                write(str(path), audio, model.sample_rate)
                elapsed = perf_counter() - started
                print(
                    f"{path.name}: {elapsed:.2f} s to WAV "
                    f"({audio.size / model.sample_rate:.2f} s of audio)",
                    flush=True,
                )


if __name__ == "__main__":
    main()
