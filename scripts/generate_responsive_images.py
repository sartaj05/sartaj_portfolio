from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIR = ROOT / 'static' / 'images' / 'projects'
AI_IMAGE = ROOT / 'static' / 'images' / 'ai-coding-core-3d.png'


def save_variant(source, width, suffix='webp'):
    with Image.open(source) as image:
        if image.width <= width:
            resized = image.copy()
        else:
            height = round(image.height * width / image.width)
            resized = image.resize((width, height), Image.Resampling.LANCZOS)
        output = source.with_name(f'{source.stem}-{width}.{suffix}')
        if suffix == 'avif':
            resized.save(output, format='AVIF', quality=62, speed=6)
        elif suffix == 'png':
            resized.save(output, format='PNG', optimize=True)
        else:
            resized.save(output, format='WEBP', quality=78, method=6)
        resized.close()


for source in sorted(PROJECT_DIR.glob('*.png')):
    for width in (480, 960, 1440):
        save_variant(source, width)

for width in (768, 1024):
    save_variant(AI_IMAGE, width, 'webp')
    save_variant(AI_IMAGE, width, 'avif')
    save_variant(AI_IMAGE, width, 'png')
