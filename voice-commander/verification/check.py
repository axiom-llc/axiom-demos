"""Reproduce the headless CLI, backend-load failure and PCM unit checks."""
import importlib.abc
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]


class MissingPortAudio(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname == "sounddevice":
            raise OSError("PortAudio library not found")
        return None


def headless():
    result = subprocess.run(
        [sys.executable, "-S", "main.py", "--help"], cwd=ROOT,
        capture_output=True, text=True, check=True,
    )
    if "--config" not in result.stdout:
        raise AssertionError("CLI options missing")
    print("RDI_ASSERTION cli-help PASS")
    sys.path.insert(0, str(ROOT))
    sys.meta_path.insert(0, MissingPortAudio())
    # Supplying speech dependencies isolates native loader failure on the baseline.
    with patch.dict(sys.modules, vosk=SimpleNamespace(Model=Mock(), KaldiRecognizer=Mock()),
                    resampy=SimpleNamespace()):
        import transcriber
        with tempfile.TemporaryDirectory() as model:
            live = transcriber.LiveTranscriber({"model_path": model})
            try:
                next(live.start_stream())
            except RuntimeError as error:
                if not isinstance(error.__cause__, OSError) or "PortAudio" not in str(error):
                    raise
            else:
                raise AssertionError("missing library was accepted")
    print("RDI_ASSERTION deferred-backend PASS")


def capture():
    import resampy
    import sounddevice
    from vosk import KaldiRecognizer, Model

    with sounddevice.RawInputStream(channels=1, dtype="int16") as stream:
        block, overflow = stream.read(1024)
        if len(block) != 2048 or overflow:
            raise RuntimeError("PortAudio did not deliver one complete PCM block")
    print("Virtual audio capture delivered 1,024 mono int16 frames.")


def unit():
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_config",
                    "test_executor", "test_transcriber"], cwd=ROOT, check=True)
    print("RDI_ASSERTION voice-suite PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["simulation"]:
        headless()
    elif sys.argv[1:] == ["unit"]:
        unit()
    elif sys.argv[1:] == ["capture"]:
        capture()
    else:
        sys.exit("usage: check.py {simulation|unit|capture}")
