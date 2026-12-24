"""Speech recognition (faster-whisper-xxl, GPU), one model at a time.
  python tools/asr.py MODEL OUTDIR [--vad] file1.wav [file2.wav ...]   MODEL: large-v2 | large-v3 | large-v3-turbo
ASR_DEVICE=cpu: run on the processor. Writes OUTDIR/<name>.srt (Japanese). Default: no voice-activity filter, so quiet lines are not skipped (but
Whisper then invents YouTube sign-offs on music/noise); --vad: silero speech detector first (for "is it speech?").
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

EXE = os.path.join(paths.WHISPER, "SpeechToText", "Purfview-Faster-Whisper-XXL", "faster-whisper-xxl.exe")


def run(model, outdir, wavs, vad=False):
    os.makedirs(outdir, exist_ok=True)
    cmd = [EXE, *wavs, "--model", model, "--language", "Japanese", "--vad_filter", str(vad),
           "--output_format", "srt", "--output_dir", outdir, "--beep_off"]
    if model in ("anime", "kotoba"):     # Japanese-trained models kept in the Patlabor project (read only)
        cmd[cmd.index("--model") + 1] = model
        cmd += ["--model_dir", os.environ.get("ASR_MODELS", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "Patlabor PSX", "work", "asr", "models"))]
    if os.environ.get("ASR_DEVICE") == "cpu":      # when the graphics card is busy: processor, 8-bit weights
        cmd += ["--device", "cpu", "--compute_type", "int8"]
    else:
        cmd += ["--compute_type", os.environ.get("ASR_TYPE", "float16")]   # half the memory of float32 (int8 is not supported by this card)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
    elif not any(n.endswith(".srt") for n in os.listdir(outdir)):
        print("NO OUTPUT:", r.stdout[-1500:])
    return r.returncode


if __name__ == "__main__":
    a = sys.argv[3:]
    vad = "--vad" in a
    sys.exit(run(sys.argv[1], sys.argv[2], [x for x in a if x != "--vad"], vad))
