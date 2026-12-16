from pathlib import Path
import base64
import hashlib
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import xml.etree.ElementTree as ET
import importlib.util
import re

# One-time asset preparation, never executed by the browser build.
spec = importlib.util.spec_from_file_location('old_branding', 'kit/scripts/install_branding.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
raw = base64.b64decode(Path('kit/branding/logo.png.b64').read_bytes())
assert hashlib.sha256(raw).hexdigest() == old.LOGO_SHA256
logo = Image.open(BytesIO(raw)).convert('RGBA')
# Preserve the design and remove only the fully transparent outer margin.
logo = logo.crop(logo.getbbox())
mono = ET.parse('kit/branding/logo-monochrome.svg').getroot().find('{http://www.w3.org/2000/svg}path').get('d')
source = Path('fennec/fenix-overlay')
out = Path('overlay')
android = '{http://schemas.android.com/apk/res/android}'

def centered(size, fraction=0.92):
    return old.centered(logo, size, fraction)

def wordmark(size, dark, combined):
    canvas = Image.new('RGBA', size)
    w,h = size
    left = 0
    if combined:
        canvas.alpha_composite(centered((h,h)), (0,0))
        left = h + round(h * 0.18)
    color = 'white' if dark else '#15141a'
    draw = ImageDraw.Draw(canvas)
    fs = max(1, round(h*0.76))
    while True:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', fs)
        box = draw.textbbox((0,0), 'Цифролис', font=font)
        if box[2]-box[0] <= w-left and box[3]-box[1] <= h or fs == 1:
            break
        fs -= 1
    # Center the whole wordmark, not just its lettering.
    text_width = box[2]-box[0]
    offset = (w-left-text_width)//2
    if combined:
        canvas = Image.new('RGBA', size)
        canvas.alpha_composite(centered((h,h)), (offset,0))
        draw = ImageDraw.Draw(canvas)
    draw.text((left+offset-box[0], (h-box[3]+box[1])//2-box[1]), 'Цифролис', font=font, fill=color)
    return canvas

def mono_xml(original, name):
    root = ET.fromstring(original)
    # Use approved emblem in the same 108dp canvas as Fennec.
    color = '#ffffffff' if name == 'ic_launcher_monochrome' else '@color/fx_mobile_tertiary'
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp" android:height="108dp"\n'
            '    android:viewportWidth="256" android:viewportHeight="256">\n'
            '    <group android:scaleX="0.58" android:scaleY="0.58"\n'
            '        android:translateX="53.76" android:translateY="53.76">\n'
            f'        <path android:fillColor="{color}" android:fillType="evenOdd"\n'
            f'            android:pathData="{mono}"/>\n'
            '    </group>\n</vector>\n')

for path in sorted(source.rglob('*')):
    if not path.is_file():
        continue
    target = out / path.relative_to(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    name = path.stem
    if path.suffix == '.xml':
        if name in ('ic_launcher_monochrome','ic_splash_logo'):
            target.write_text(mono_xml(path.read_text(), name))
        elif name == 'ic_launcher_foreground':
            # A static color vector, using the existing emblem, only for the
            # drawable resource; adaptive icons use the density-specific WebP.
            target.write_text(old.vector_xml(path.read_text(), centered((192,192), .58)))
        else:
            target.write_bytes(path.read_bytes())
        ET.parse(target)
    elif path.suffix == '.webp':
        with Image.open(path) as template:
            size = template.size
            if name == 'fenix_search_widget':
                art = template.convert('RGBA')
                draw = ImageDraw.Draw(art)
                draw.rectangle((55,45,145,132), fill=art.getpixel((155,90)))
                art.alpha_composite(centered((80,80)), (60,48))
            elif name.startswith('ic_logo_wordmark_') or name.startswith('ic_wordmark_text_'):
                art = wordmark(size, 'private' in name, name.startswith('ic_logo_wordmark_'))
            elif name in ('ic_launcher','ic_launcher_round'):
                art = Image.new('RGBA', size)
                draw = ImageDraw.Draw(art)
                if name.endswith('_round'):
                    draw.ellipse((0,0,size[0]-1,size[1]-1), fill='#F0F3FA')
                else:
                    draw.rounded_rectangle((0,0,size[0]-1,size[1]-1), radius=round(size[0]*.18), fill='#F0F3FA')
                art.alpha_composite(centered(size,.86))
            else:
                art = centered(size, .58 if name == 'ic_launcher_foreground' else .94)
            art.save(target, 'WEBP', lossless=True)
        assert Image.open(target).size == size
    else:
        raise ValueError(path)
    data = base64.b64encode(target.read_bytes()).decode()
    for i in range(0,len(data),6000):
        print('ASSET\t'+str(target.relative_to(out))+'\t'+str(i//6000)+'\t'+data[i:i+6000])
assert sorted(p.relative_to(source) for p in source.rglob('*') if p.is_file()) == sorted(p.relative_to(out) for p in out.rglob('*') if p.is_file())
print('OVERLAY_COUNT='+str(len(list(p for p in out.rglob('*') if p.is_file()))))
# Transfer the upstream sharing patch exactly as it is.
data=base64.b64encode(Path('fennec/fenix-disable-sent-from-fx.patch').read_bytes()).decode()
print('PATCH_B64='+data)
