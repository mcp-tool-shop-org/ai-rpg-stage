"""Deterministic cross-platform fuzz corpus and Python gate regression tests."""

from __future__ import annotations

import contextlib
import io
import json
import os
import random
import struct
import sys
import tempfile
import wave
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fuzz.fuzz_ai_rpg_stage import (
    TestOneInput,
    andon_wav,
    build_manifest,
    diamond_clip,
    iso_andon,
    synth_felt_pack,
)


def test_empty_input() -> None:
    TestOneInput(b"")


@pytest.mark.parametrize("selector", range(5))
def test_targeted_edge_cases(selector: int) -> None:
    TestOneInput(bytes([selector]))
    TestOneInput(bytes([selector, 0, 0, 0, 0, 0]))
    TestOneInput(bytes([selector, 1, 255, 128, 64, 32, 16]))


def test_iso_andon_import_missing_size_limit_value() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        png = os.path.join(tmpdir, "ground_test.png")
        Image.new("RGBA", (256, 128), (0, 0, 0, 0)).save(png)
        with open(png + ".import", "w", encoding="utf-8") as fh:
            fh.write("[params]\nprocess/size_limit=\n")
        res = iso_andon.gate(png, "ground", (1, 1))
        assert res["gates"]["9"]["ok"] is False
        assert "missing" in res["gates"]["9"]["detail"]


def test_iso_andon_rejects_non_positive_footprint() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        png = os.path.join(tmpdir, "shed.png")
        Image.new("RGBA", (32, 32), (0, 0, 0, 0)).save(png)
        with pytest.raises(ValueError, match="footprint"):
            iso_andon.gate(png, "structure", (0, 1))


def test_build_manifest_handles_non_dict_and_corrupt_json() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        png = os.path.join(tmpdir, "plate.png")
        Path(png).write_bytes(b"")
        Path(os.path.join(tmpdir, "plate.andon.json")).write_text("[1, 2, 3]", encoding="utf-8")
        Path(os.path.join(tmpdir, "plate.render.json")).write_text('"not-a-dict"', encoding="utf-8")
        assert build_manifest.andon_of(png) == (None, None)
        assert build_manifest.render_of(png) == {}

        Path(os.path.join(tmpdir, "plate.andon.json")).write_text("{bad json", encoding="utf-8")
        assert build_manifest.andon_of(png) == (None, None)

        Path(os.path.join(tmpdir, "plate.andon.json")).write_bytes(b"\xff\xfe\x00")
        Path(os.path.join(tmpdir, "plate.render.json")).write_bytes(b"\xff\xfe\x00")
        assert build_manifest.andon_of(png) == (None, None)
        assert build_manifest.render_of(png) == {}


def test_andon_wav_zero_frames_and_odd_bytes() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = os.path.join(tmpdir, "empty.wav")
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(b"")

        ch, sw, sr, n, x = andon_wav.read(wav_path)
        assert (ch, sw, sr, n, x) == (1, 2, 44100, 0, None)
        assert andon_wav.centroid(x, sr) == 0.0

        manifest = {
            "entries": [
                {"id": "music_dread", "path": "empty.wav", "role": "stem", "loop": True}
            ]
        }
        Path(os.path.join(tmpdir, "MANIFEST.json")).write_text(json.dumps(manifest), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            rc = andon_wav.main(here=tmpdir)
        assert rc == 1

        # Odd-length PCM payload (truncated sample)
        odd_wav = os.path.join(tmpdir, "odd.wav")
        # Minimal RIFF/WAVE header with 3 bytes in data chunk
        fmt_chunk = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, 44100, 88200, 2, 16)
        data_chunk = b"data" + struct.pack("<I", 3) + b"\x01\x02\x03"
        riff = b"RIFF" + struct.pack("<I", 4 + len(fmt_chunk) + len(data_chunk)) + b"WAVE" + fmt_chunk + data_chunk
        Path(odd_wav).write_bytes(riff)
        _, _, _, _, odd_x = andon_wav.read(odd_wav)
        assert odd_x is not None and len(odd_x) == 1


def test_diamond_clip_guards() -> None:
    with pytest.raises(ValueError):
        diamond_clip.diamond_alpha(0, 16)
    with pytest.raises(ValueError):
        diamond_clip.diamond_alpha(16, 16, feather=0.0)
    alpha = diamond_clip.diamond_alpha(32, 16, ss=2, feather=1.0)
    assert alpha.shape == (16, 32)


def test_synth_felt_guards() -> None:
    assert len(synth_felt_pack.env(0, 0.01, 0.01)) == 0
    assert len(synth_felt_pack.normalise(synth_felt_pack.t(0.0))) == 0
    with pytest.raises(ValueError):
        synth_felt_pack.lowpass(synth_felt_pack.t(0.01), 0.0)
    with pytest.raises(ValueError):
        synth_felt_pack.make_loop(synth_felt_pack.t(0.01), 0)


def test_committed_felt_pack_passes_andon() -> None:
    with contextlib.redirect_stdout(io.StringIO()):
        rc = andon_wav.main()
    assert rc == 0


def test_committed_dimetric_plates_pass_andon() -> None:
    root = ROOT / "assets" / "dimetric"
    manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    checked = 0
    for entry in manifest["entries"]:
        if entry.get("phase", 0) == 0 or entry.get("andon") != "pass":
            continue
        fp = tuple(entry.get("footprint", [1, 1]))
        res = iso_andon.gate(str(root / entry["path"]), entry["kind"], fp)
        assert res["pass"] is True, f"{entry['id']} failed ANDON: {res['gates']}"
        checked += 1
    assert checked > 0


def test_deterministic_prng_corpus() -> None:
    rng = random.Random(71)
    for _ in range(150):
        size = rng.randint(1, 256)
        payload = bytes(rng.getrandbits(8) for _ in range(size))
        TestOneInput(payload)
