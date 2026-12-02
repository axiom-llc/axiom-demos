# Headless transcription verification

At a8aaae32d94decd73ec6a81a8d882fb0196da1de, importing the transcription module with a simulated missing PortAudio shared library raised OSError before a stream was requested. A separate test in a dependency-light Python environment found that even CLI help imported resampy. Hosted CI installed libportaudio2, so its successful checks did not exercise either startup condition.

The CLI now parses arguments before loading the transcription module. The transcriber checks the model path before importing Vosk and imports the capture backend when the generator is first advanced. A missing sounddevice binding or native library raises a message identifying both dependencies and retains the original exception. Audio-device selection, sample conversion and recognition use the existing stream implementation.

Run from voice-commander:

    python verification/check.py unit
    python verification/check.py simulation

The unit suite covers configuration, mocked command execution and deterministic PCM delivery across partial recognition. The simulation runs CLI help with site packages disabled and injects a missing-native-library error at import. The hosted workflow also imports real audio dependencies and reads 1,024 mono int16 frames through a virtual PulseAudio source on Python 3.11 and 3.12. Neither mock audio nor this virtual device measures speech accuracy, microphone hardware or acoustic latency.

Hosted run 46797508889 demonstrated a distinct failure with libportaudio2 present: the sounddevice import raised PortAudioError (-9999) because PulseAudio could not connect to a server. Hosted capture therefore starts a session-local server and selects the null sink monitor. The headless CLI and missing-library checks run first.
