import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from fixture import FFMPEG, FRAME, GRAY, H, HERE, W, ZOOM


def frame_from_video(video, timestamp=1.0, vp_alpha=False):
    decoder = ['-c:v', 'libvpx-vp9'] if vp_alpha == 'vp9' else ['-c:v', 'libvpx'] if vp_alpha else []
    command = [str(FFMPEG), '-nostdin', '-hide_banner', '-loglevel', 'error', *decoder,
               '-i', str(video), '-ss', str(timestamp), '-frames:v', '1', '-c:v', 'png',
               '-f', 'image2pipe', '-pix_fmt', 'rgba', '-']
    from io import BytesIO
    data = subprocess.check_output(command)
    return Image.open(BytesIO(data)).convert('RGBA')


def rgb_composite(img):
    gray = Image.new('RGBA', img.size, (GRAY, GRAY, GRAY, 255))
    return Image.alpha_composite(gray, img).convert('RGB')


def sample_key():
    source_frame = frame_from_video(HERE / 'locked-screen.mp4')
    x, y = 222, 115
    pixels = np.asarray(source_frame.crop((x-2, y-2, x+3, y+3)))[:, :, :3]
    return ''.join(f'{round(val):02X}' for val in np.median(pixels, axis=(0, 1)))


def verify_frame(img):
    rgb = np.asarray(img)
    # Match the six tile interiors at the fixed position, plus the dark lead-in bar.
    # The marker stays inside the opaque base, outside the scoring band.
    levels = [float(np.median(rgb[311:315, 288+bit*9:291+bit*9, :3])) for bit in range(6)]
    expected_bits = [bool(FRAME & 1 << bit) for bit in range(6)]
    if any((level < 180 if expected else level > 105) for level, expected in zip(levels, expected_bits)):
        raise ValueError(f'Frame marker mismatch at the fixed position: {levels}')
    return levels


def measure(path, label, encoding=None, timestamp=1.0, paired_reference=None, viewport=None):
    suffix = path.suffix.lower()
    img = Image.open(path).convert('RGBA') if suffix == '.png' else frame_from_video(path, timestamp, encoding)
    original_size = img.size
    if viewport is not None:
        img = img.crop(viewport)
    if img.width * H != img.height * W:
        raise ValueError(f'Expected 16:9 canvas, got {img.size}.')
    if img.size != (W, H):
        img = img.resize((W, H), Image.Resampling.LANCZOS)
    marker = verify_frame(paired_reference if paired_reference is not None else img)
    truth = Image.open(HERE / 'truth-rgba.png').convert('RGBA')
    alpha = np.asarray(truth.getchannel('A'))
    mask = Image.fromarray(np.uint8(alpha >= 128) * 255)
    # Four pixels of Chebyshev distance (a 9 × 9 neighborhood), across the same whole contour.
    outer = (np.asarray(mask.filter(ImageFilter.MaxFilter(9))) != 0) & (alpha < 128)
    inner = (np.asarray(mask.filter(ImageFilter.MinFilter(9))) == 0) & (alpha == 255)
    composite = rgb_composite(img)
    pixels = np.asarray(composite).astype(np.int16)
    reference = np.asarray(rgb_composite(truth)).astype(np.int16)
    green_excess = pixels[:, :, 1] - np.maximum(pixels[:, :, 0], pixels[:, :, 2])
    green = int(np.count_nonzero(outer & (green_excess >= 16)))
    outer_error = int(np.count_nonzero(outer & (np.max(np.abs(pixels-reference), axis=2) >= 16)))
    surviving_contrast = np.max(np.abs(pixels - GRAY), axis=2)
    expected_contrast = np.max(np.abs(reference - GRAY), axis=2)
    # Opaque ground-truth edge pixels whose source contrast falls by at least 75%.
    loss = int(np.count_nonzero(inner & (surviving_contrast * 4 <= expected_contrast)))
    zoom = composite.crop(ZOOM)
    zoom.resize((zoom.width*3, zoom.height*3), Image.Resampling.NEAREST).save(HERE / (label+'-edge.png'))
    img.save(HERE / (label+'-frame.png'))
    result = dict(toolRun=label, exportFile=path.name, exportSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  frameIndex=FRAME, exportTimestamp=timestamp, exportSize=original_size, nativeViewport=viewport,
                  markerMedian=marker,
                  greenPixels=green, outerBandPixels=int(outer.sum()),
                  greenPercent=100*green/outer.sum(), lowContrastPixels=loss, innerBandPixels=int(inner.sum()),
                  outerColorErrorPixels=outer_error, outerColorErrorPercent=100*outer_error/outer.sum(),
                  lowContrastPercent=100*loss/inner.sum())
    (HERE / (label+'-measurement.json')).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


def ffmpeg_runs():
    video = HERE / 'locked-screen.mp4'
    version = subprocess.check_output([str(FFMPEG), '-version'], text=True).splitlines()[0]
    key = sample_key()
    for run, settings in [('default', ''), ('tuned', ':similarity=0.16:blend=0.11')]:
        label = 'ffmpeg-' + run
        result_dir = HERE / label
        result_dir.mkdir(exist_ok=True)
        command = [str(FFMPEG), '-y', '-nostdin', '-hide_banner', '-loglevel', 'error', '-i', str(video),
                   '-vf', f'chromakey=color=0x{key}{settings},format=rgba', '-threads', '4',
                   '-start_number', '0', str(result_dir / '%04d.png')]
        start = time.perf_counter()
        subprocess.run(command, check=True)
        elapsed = time.perf_counter() - start
        assert len(list(result_dir.glob('*.png'))) == 60
        record = dict(version=version, command=command, elapsedSeconds=elapsed, keyHex=key,
                      run=run, pixels='straight RGBA', frames=60)
        (HERE / (label+'-run.json')).write_text(json.dumps(record, indent=2) + '\n')
        measure(result_dir / '0024.png', label)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('file', nargs='?')
    parser.add_argument('label', nargs='?')
    parser.add_argument('--ffmpeg', action='store_true')
    parser.add_argument('--vp', choices=['vp8','vp9'])
    parser.add_argument('--time', type=float, default=1)
    parser.add_argument('--viewport', type=int, nargs=4)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    if args.ffmpeg:
        ffmpeg_runs()
    else:
        reference = Image.open(args.reference).convert('RGBA') if args.reference else None
        measure(Path(args.file).resolve(), args.label, args.vp, args.time, paired_reference=reference, viewport=args.viewport)
