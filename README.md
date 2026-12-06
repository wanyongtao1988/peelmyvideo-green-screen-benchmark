# PeelMyVideo green screen benchmark

On one synthetic 640 × 360 clip, tuned RemoveGreen, FFmpeg and PeelMyVideo left 0, 2 and 83 residual green pixels out of 7,015, respectively. In those same runs, 15.77% to 16.14% of the outer-edge pixels differed from the clean reference by at least 16 levels in a color channel.

PeelMyVideo ran this comparison and included its own product. The method, the fixture, the exports and the measurement scripts are in this repository. Read the figures with that disclosure in mind.

- [Benchmark page](https://peelmyvideo.com/green-screen-benchmark)
- [PeelMyVideo, a browser chroma-key tool](https://peelmyvideo.com/)

This v1.0.0 pack matches the public benchmark-data.zip on that page. It contains only original material generated for the test. It does not include third-party stock footage used elsewhere on the site.

## What was measured

Every run started with the same 60-frame, 24 fps MP4. We scored the frame at 1.000 seconds (frame 24, counted from zero). Six tiles inside the microphone stand identify the frame. For color keyers with a custom swatch, we started by sampling a patch of the screen. PeelMyVideo chose its color automatically.

To compare exports, we composited transparency on neutral gray, RGB 128/128/128. The measurement uses the outer pixels up to four pixels from the 50% alpha boundary, and the fully opaque pixels in the four-pixel inner band.

- Residual green counts outer pixels where green exceeds both red and blue by at least 16 on the 0–255 scale. Percentage = 100 × count ÷ 7,015.
- Outer difference counts outer pixels where any color channel differs from the clean reference by at least 16.
- Inner loss counts opaque inner pixels whose strongest channel contrast against gray drops to one quarter or less of the reference value. Percentage = 100 × count ÷ 2,795.

Tests ran on Windows 11. Times cover import through export for each workflow. PeelMyVideo and RemoveGreen exported full WebM clips. FFmpeg and AviSynth+ exported complete PNG sequences. Blender and Natron rendered a single PNG from the video. OBS Studio and ImageMagick keyed a still decoded from the target frame.

The footage contains one synthetic subject and one screen gradient. The numbers can change with real hair, motion blur, green clothing or a different backdrop.

## Files

- `locked-screen.mp4` — original 60-frame test video. Score frame 24, counted from zero, at 1.000 s.
- `truth-rgba.png` — clean reference with straight alpha at that frame.
- `exports/` — the full exported WebM, or the original exported PNG for the scored frame. For PNG-sequence workflows, this is the scored PNG.
- `scored-frames/` — the RGBA input to the measurement after frame selection, any padded-canvas crop, and any resize. For OBS, the pack also includes the decoded test frame supplied to its still-image source. OBS itself exported an already composited PNG.
- `measurements.json` — clip and export hashes, viewport coordinates, pixel counts, settings and elapsed seconds.
- `measure.py` — the published protocol. Install Pillow and NumPy (`requirements.txt`). To inspect a video or regenerate the original fixture, put FFmpeg on PATH. The scored PNGs can be rechecked without FFmpeg.
- `fixture.py` — generates the original clip and reference.

The original clip and reference were generated for this benchmark. The fixture license recorded in `measurements.json` is: “Original artwork generated for this benchmark.” This deposit also places the data under CC BY 4.0 and the scripts under MIT, as stated below.

## Tools in the comparison

Each tool was run once with its default settings and once tuned, except where the method page notes a single-frame or incomplete workflow.

| Tool | Version | Access |
| --- | --- | --- |
| OBS Studio | 33.0.1 | Free |
| RemoveGreen | Web, build undisclosed | Free tier / online |
| PeelMyVideo | Web build 20261108-hero-video | Free / online |
| FFmpeg | 9.0.2 | Free |
| Blender | 4.5.16 LTS | Free |
| Natron | 2.5.0, ChromaKeyer 1.1 | Free |
| ImageMagick | 7.1.2-35 Q8 | Free |
| AviSynth+ | 3.7.5 / FFMS2 5.0 | Free |

DaVinci Resolve, CapCut Web, Adobe Premiere, Adobe After Effects, Kapwing, Shotcut, GStreamer and Ezgif were recorded as unmeasured in this run. See the [benchmark page](https://peelmyvideo.com/green-screen-benchmark) for why each was omitted.

## Remeasure a scored PNG

```sh
python -m pip install -r requirements.txt
python measure.py scored-frames/ffmpeg-tuned.png check-ffmpeg
```

For an OBS PNG, pass the corresponding decoded frame as the independent frame-marker reference:

```sh
python measure.py scored-frames/obs-default.png check-obs --reference scored-frames/obs-frame-input-default.png
```

## Licenses

The fixture video and reference, tool exports, scored frames, `measurements.json` and this README are licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-DATA). Attribute the dataset to PeelMyVideo and cite the version you use.

The source code in `fixture.py`, `measure.py` and `requirements.txt` is licensed under the [MIT License](LICENSE-CODE).

## Cite this benchmark

PeelMyVideo. (2026). *PeelMyVideo green screen benchmark* (v1.0.0) [Data set]. https://doi.org/10.5281/zenodo.24893170

DOI: [10.5281/zenodo.24893170](https://doi.org/10.5281/zenodo.24893170) ([Zenodo record](https://zenodo.org/records/24893170)).



















































