import hashlib
import json
import random
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


HERE = Path(__file__).resolve().parent
FFMPEG = 'ffmpeg'
W, H, FPS, COUNT = 640, 360, 24, 60
FRAME = 24
S = 4
ZOOM = (234, 42, 401, 177)
GRAY = 128
RNG = random.Random(20261115)


def polygon(draw, points, fill):
    draw.polygon([(x * S, y * S) for x, y in points], fill=fill)


def ellipse(draw, box, fill):
    draw.ellipse(tuple(v * S for v in box), fill=fill)


def line(draw, points, fill, width):
    draw.line([(round(x * S), round(y * S)) for x, y in points], fill=fill,
              width=max(1, round(width * S)), joint='curve')


def subject(frame):
    art = Image.new('RGBA', (W * S, H * S))
    draw = ImageDraw.Draw(art)
    line(draw, [(311, 221), (320, 249), (345, 267), (406, 281), (429, 306), (424, 335)], '#382e40', 4)
    line(draw, [(311, 222), (321, 249), (345, 266), (406, 280), (429, 305), (424, 334)], '#5b4c63', 1)
    polygon(draw, [(302, 204), (322, 204), (326, 314), (300, 314)], '#252a3c')
    polygon(draw, [(309, 212), (314, 212), (316, 311), (310, 311)], '#676178')
    ellipse(draw, (250, 300, 381, 333), '#212334')
    ellipse(draw, (250, 297, 381, 326), '#413e53')
    ellipse(draw, (257, 301, 374, 322), '#302d43')
    polygon(draw, [(280, 124), (347, 124), (340, 214), (326, 231), (297, 231), (283, 218)], '#642a4a')
    polygon(draw, [(282, 139), (295, 144), (301, 218), (311, 230), (298, 230), (286, 216)], '#ab4b61')
    polygon(draw, [(330, 142), (346, 138), (339, 216), (327, 231), (319, 231), (329, 214)], '#45243e')
    ellipse(draw, (296, 161, 328, 188), '#391c39')
    ellipse(draw, (302, 166, 321, 183), '#c19cbe')
    ellipse(draw, (307, 169, 318, 180), '#523455')
    outline = [(263, 129), (255, 111), (258, 89), (269, 71), (288, 58), (310, 54),
               (334, 58), (355, 72), (370, 94), (372, 115), (364, 134), (345, 144),
               (311, 148), (281, 143), (268, 136)]
    rng = random.Random(20261115)
    for index, (x, y) in enumerate(outline):
        nx, ny = outline[(index + 1) % len(outline)]
        for step in range(27):
            base_x = x + (nx - x) * step / 27
            base_y = y + (ny - y) * step / 27
            extent = rng.uniform(.5, 11)
            tip = (base_x + (base_x - 312) / 65 * extent + rng.uniform(-2, 2),
                   base_y + (base_y - 105) / 57 * extent - rng.uniform(0, 4))
            color = (rng.randint(37, 105), rng.randint(35, 76), rng.randint(54, 118),
                     rng.randint(105, 240))
            line(draw, [(base_x, base_y), tip], color, rng.uniform(.27, 1.4))
    polygon(draw, outline, '#282336')
    for _ in range(1400):
        x, y = rng.uniform(258, 367), rng.uniform(56, 147)
        if ((x - 313) / 55) ** 2 + ((y - 101) / 44) ** 2 > .96:
            continue
        value = min(104, rng.randint(38, 95) + round((311 - x) * .25))
        line(draw, [(x, y), (x + rng.uniform(1, 4), y + rng.uniform(-2, 1))],
             (value, value - 9, value + 13), rng.uniform(.27, 1.2))
    # Six contrast-coded tiles uniquely identify every sampled frame even after recompression.
    polygon(draw, [(282, 306), (343, 306), (343, 319), (282, 319)], '#422958')
    for bit in range(6):
        x = 286 + bit * 9
        value = '#f5ece8' if frame & (1 << bit) else '#392149'
        polygon(draw, [(x, 309), (x+6, 309), (x+6, 316), (x, 316)], value)
    small = art.resize((W, H), Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (W, H))
    canvas.paste(small, (frame - FRAME, 0))
    return canvas


def screen():
    y, x = np.indices((H, W), dtype=np.float32)
    corner = np.sqrt(((x - 268) / 450) ** 2 + ((y - 112) / 390) ** 2)
    ragged = 6 * np.cos(x / 46 + y / 80) + 3 * np.sin(y / 32 - x / 76)
    pixels = np.stack((7 + 14 * corner + ragged / 2,
                       184 - 47 * corner + ragged,
                       63 + 10 * corner - ragged), axis=-1)
    return Image.fromarray(np.uint8(np.clip(pixels, 0, 255)), mode='RGB').convert('RGBA')


def main():
    source = HERE / 'locked-screen.mp4'
    if source.exists():
        raise SystemExit('The source is already locked. Verify its hash in fixture.json.')
    backdrop = screen()
    process = subprocess.Popen([str(FFMPEG), '-hide_banner', '-loglevel', 'error', '-n',
        '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', f'{W}x{H}', '-framerate',
        str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v',
        'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace',
        'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', '-movflags', '+faststart',
        str(source)], stdin=subprocess.PIPE)
    for index in range(COUNT):
        art = subject(index)
        process.stdin.write(Image.alpha_composite(backdrop, art).convert('RGB').tobytes())
        if index == FRAME:
            art.save(HERE / 'truth-rgba.png')
    process.stdin.close()
    if process.wait() != 0:
        raise SystemExit('Source encoding failed.')
    metadata = dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(), width=W, height=H,
                    fps=FPS, frames=COUNT, frameZeroBased=FRAME, ptsSeconds=FRAME/FPS,
                    cropPx=ZOOM, compositeGray=GRAY, license='Original artwork generated for this benchmark.')
    (HERE / 'fixture.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(json.dumps(metadata, indent=2))


if __name__ == '__main__':
    main()
