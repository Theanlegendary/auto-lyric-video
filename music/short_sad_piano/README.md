# The Rain Remembers

A short sad piano instrumental, composed and synthesized from scratch for the Fade Replay channel.

| | |
|---|---|
| **Duration** | 42.0 s |
| **Key** | A minor |
| **Tempo** | 64 BPM, 4/4 |
| **Instrumentation** | Felt-style piano, distant rain, one soft thunder swell, stereo hall reverb |
| **Master** | 44.1 kHz / 16-bit stereo, true peak -1.0 dBFS, ~-13 LUFS |

## Structure

`Am | Fmaj7 | C | G | Am | Em | Fmaj7 | C | G | Am`

- Sparse right-hand melody over flowing left-hand broken chords.
- Rain bed and a low thunder rumble at ~16 s for the sad, rainy mood.
- 0.9 s fade-in and 3.8 s fade-out; the final bar resolves to A minor.

## Files

| File | Description |
|---|---|
| `the_rain_remembers.wav` | Lossless 16-bit / 44.1 kHz stereo master |
| `the_rain_remembers.mp3` | 320 kbps MP3 with title/artist metadata |
| `compose_the_rain_remembers.py` | Full composition + synthesis source (numpy, ffmpeg for MP3) |

## Regenerate

```bash
python compose_the_rain_remembers.py
```

No samples or external audio are used — every note, the rain, the thunder and the reverb
impulse response are generated procedurally, so the result is reproducible from the script.
