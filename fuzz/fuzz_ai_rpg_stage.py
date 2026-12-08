"""Atheris fuzzing harness for ai-rpg-stage Python asset gates and DSP/imaging utilities.

Strictly CPU-only: never invokes Blender, Godot, Ollama, or network calls.
Exercises:
- `assets/dimetric/andon/iso_andon.py` (`gate`, `_kind_from_name`, `_fit_angle`, `_box_blur`, `_checker_score`)
- `assets/dimetric/andon/build_manifest.py` (`andon_of`, `render_of`)
- `assets/dimetric/camera/diamond_clip.py` (`diamond_alpha`)
- `assets/felt/andon_wav.py` (`read`, `centroid`, `main`)
- `assets/felt/synth_felt_pack.py` (`t`, `env`, `lowpass`, `highpass`, `make_loop`, `drone`, `sting`, `normalise`, `write_wav`)
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _sub in (
    ROOT / "assets" / "dimetric" / "andon",
    ROOT / "assets" / "dimetric" / "camera",
    ROOT / "assets" / "felt",
):
    if str(_sub) not in sys.path:
        sys.path.insert(0, str(_sub))

try:
    import atheris
except ImportError:  # pragma: no cover - native atheris wheel runs on Linux fuzzers
    atheris = None  # type: ignore[assignment]

if atheris is not None:  # pragma: no cover
    with atheris.instrument_imports():
        import andon_wav
        import build_manifest
        import diamond_clip
        import iso_andon
        import numpy as np
        import synth_felt_pack
        from PIL import Image
else:
    import andon_wav
    import build_manifest
    import diamond_clip
    import iso_andon
    import numpy as np
    import synth_felt_pack
    from PIL import Image

_KINDS = ("ground", "structure", "prop")
_MODES = ("RGBA", "RGB", "L", "LA", "P", "1")


def _decode_str(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace")


def _fuzz_iso_andon(data: bytes) -> None:
    text = _decode_str(data[:256])
    kind = iso_andon._kind_from_name(text)
    assert kind in _KINDS

    pts = [(float(data[i]), float(data[i + 1])) for i in range(0, min(len(data) - 1, 64), 2)]
    angle = iso_andon._fit_angle(pts)
    if angle is not None:
        assert 0.0 <= angle <= 90.0

    # Exercise _box_blur and _checker_score on bounded deterministic buffers
    h = 8 + (data[0] % 25) if data else 8
    w = 8 + (data[1] % 25) if len(data) > 1 else 8
    seed_arr = np.frombuffer(data[: h * w].ljust(h * w, b"\x00"), dtype=np.uint8).reshape(h, w).astype(float)
    blurred = iso_andon._box_blur(seed_arr, 4)
    assert blurred.shape == (h, w)

    if len(data) >= 4:
        rgb = np.zeros((64, 64, 3), dtype=np.uint8)
        alpha = np.full((64, 64), 255, dtype=np.uint8)
        rgb[:, :, 0] = data[0]
        rgb[:, :, 1] = data[1]
        rgb[:, :, 2] = data[2]
        rgb[::2, ::2, :] = data[3]
        score = iso_andon._checker_score(rgb, alpha, 8)
        assert score >= 0.0

    with tempfile.TemporaryDirectory() as tmpdir:
        png_path = os.path.join(tmpdir, "sample.png")
        imp_path = png_path + ".import"
        use_synth = len(data) >= 6 and (data[0] & 1) == 1
        if use_synth:
            mode = _MODES[data[1] % len(_MODES)]
            sw = 8 + (data[2] % 64)
            sh = 8 + (data[3] % 64)
            color = (data[4], data[5], data[0], data[1]) if mode == "RGBA" else data[4]
            im = Image.new(mode, (sw, sh), color=color)
            if mode == "RGBA" and sw >= 16 and sh >= 16:
                px = im.load()
                for x in range(4, min(sw - 4, 12)):
                    for y in range(4, min(sh - 4, 12)):
                        px[x, y] = (120, 120, 120, 200)
            im.save(png_path)
            im.close()
        else:
            with open(png_path, "wb") as fh:
                fh.write(data[:65536])

        if len(data) >= 2 and (data[1] & 1) == 1:
            with open(imp_path, "w", encoding="utf-8", errors="replace") as fh:
                fh.write(_decode_str(data[:512]))

        sel_kind = _KINDS[data[0] % 3] if data else "ground"
        fp = (1 + (data[1] % 3), 1 + (data[2] % 3)) if len(data) >= 3 else (1, 1)
        res = iso_andon.gate(png_path, sel_kind, fp, slab=bool(data and data[0] & 2))
        assert isinstance(res, dict)
        assert "andon_version" in res


def _fuzz_build_manifest(data: bytes) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        png_path = os.path.join(tmpdir, "plate.png")
        with open(png_path, "wb") as fh:
            fh.write(b"")

        split = len(data) // 2
        andon_path = os.path.join(tmpdir, "plate.andon.json")
        render_path = os.path.join(tmpdir, "plate.render.json")
        with open(andon_path, "wb") as fh:
            fh.write(data[:split])
        with open(render_path, "wb") as fh:
            fh.write(data[split:])

        cand, parsed = build_manifest.andon_of(png_path)
        assert (cand is None and parsed is None) or (isinstance(cand, str) and isinstance(parsed, dict))

        render = build_manifest.render_of(png_path)
        assert isinstance(render, dict)


def _fuzz_diamond_clip(data: bytes) -> None:
    if len(data) < 4:
        w, h, ss, feather = 4, 4, 1, 1.0
    else:
        w = (data[0] % 65) - 2
        h = (data[1] % 65) - 2
        ss = (data[2] % 5) - 1
        feather = ((data[3] % 20) - 2) / 4.0

    if w <= 0 or h <= 0 or ss <= 0 or feather <= 0:
        try:
            diamond_clip.diamond_alpha(w, h, ss=ss, feather=feather)
        except ValueError:
            return
        raise AssertionError("Expected ValueError for non-positive diamond_alpha args")

    alpha = diamond_clip.diamond_alpha(w, h, ss=ss, feather=feather)
    assert alpha.shape == (h, w)
    assert float(alpha.min()) >= 0.0
    assert float(alpha.max()) <= 1.0


def _fuzz_andon_wav(data: bytes) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = os.path.join(tmpdir, "sample.wav")
        with open(wav_path, "wb") as fh:
            fh.write(data[:65536])

        with contextlib.suppress(wave.Error, EOFError, OSError, ValueError):
            ch, sw, sr, n, x = andon_wav.read(wav_path)
            _ = (ch, sw, n)
            c = andon_wav.centroid(x, sr)
            assert c >= 0.0

        # Also exercise manifest validation with fuzzed MANIFEST.json and a tiny WAV
        man_path = os.path.join(tmpdir, "MANIFEST.json")
        if data and (data[0] & 1):
            with open(man_path, "wb") as fh:
                fh.write(data[1:2048])
        else:
            n_frames = (data[1] % 64) if len(data) > 1 else 0
            sr = (44100, 22050, 8000, 0)[data[2] % 4] if len(data) > 2 else 44100
            if sr > 0:
                with wave.open(wav_path, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sr)
                    wf.writeframes(b"\x00\x01" * n_frames)
            manifest = {
                "entries": [
                    {
                        "id": "ui_click",
                        "path": "sample.wav",
                        "role": "ui",
                        "loop": bool(data and (data[0] & 2)),
                        "seconds": 0.01,
                    }
                ]
            }
            with open(man_path, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh)

        with contextlib.redirect_stdout(io.StringIO()):
            rc = andon_wav.main(here=tmpdir)
        assert rc in (0, 1)


def _fuzz_synth_felt(data: bytes) -> None:
    b0 = data[0] if data else 1
    b1 = data[1] if len(data) > 1 else 1
    seconds = (b0 % 5) * 0.005
    cutoff = float(b1 * 10 - 20)

    tt = synth_felt_pack.t(seconds)
    e = synth_felt_pack.env(len(tt), 0.001, 0.002)
    assert len(e) == len(tt)

    norm_empty = synth_felt_pack.normalise(np.zeros(0, dtype=float))
    assert len(norm_empty) == 0

    if cutoff <= 0:
        with contextlib.suppress(ValueError):
            synth_felt_pack.lowpass(tt, cutoff)
            raise AssertionError("Expected ValueError for non-positive cutoff")
    else:
        sig = synth_felt_pack.drone(max(0.01, seconds), [110.0, 220.0], 0.002, 0.5)
        filtered = synth_felt_pack.highpass(sig, cutoff)
        normed = synth_felt_pack.normalise(filtered)
        if len(normed) >= 4:
            looped = synth_felt_pack.make_loop(normed, len(normed) // 2, fade_s=0.001)
            with tempfile.TemporaryDirectory() as tmpdir:
                out_wav = os.path.join(tmpdir, "out.wav")
                synth_felt_pack.write_wav(out_wav, looped)
                assert os.path.isfile(out_wav)


def TestOneInput(data: bytes) -> None:
    """Atheris entry point — dispatches across all CPU-safe Python surfaces."""
    if not data:
        _fuzz_iso_andon(b"")
        _fuzz_build_manifest(b"")
        _fuzz_diamond_clip(b"")
        _fuzz_andon_wav(b"")
        _fuzz_synth_felt(b"")
        return

    selector = data[0] % 5
    payload = data[1:]
    if selector == 0:
        _fuzz_iso_andon(payload)
    elif selector == 1:
        _fuzz_build_manifest(payload)
    elif selector == 2:
        _fuzz_diamond_clip(payload)
    elif selector == 3:
        _fuzz_andon_wav(payload)
    else:
        _fuzz_synth_felt(payload)


def main() -> None:  # pragma: no cover
    if atheris is None:
        raise SystemExit("atheris is required to run continuous fuzzing")
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":  # pragma: no cover
    main()
