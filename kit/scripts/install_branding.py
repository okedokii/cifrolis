#!/usr/bin/env python3
"""Rebrand Fenix release resources without changing application identity."""
import argparse
import base64
from collections import defaultdict
import hashlib
from io import BytesIO
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont, ImageOps

LOGO_SHA256 = '551c8ffc150a1648b997ab1774e8cafa1dadd64aa629be97439538b48dac698d'
MONO_SHA256 = '82bb160406ca633840dbc5875e5bf7eb1dd84b6040c85c9115a1d6bcb40b52e9'
ANDROID = '{http://schemas.android.com/apk/res/android}'
BRAND = 'Цифролис'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
ROOT = Path(__file__).resolve().parents[1]
# Preserve real service names, upstream legal documents, and instructions to
# use Firefox on another device. Only edit known app-facing resource values.
TEXT_KEYS = frozenset('''
firefox
app_name
app_name_firefox
preferences_sync_debug_quit_button_title
preferences_sync_debug_quit_button_summary
profiler_filter_firefox
profiler_filter_firefox_explain
profiler_filter_graphics_explain
profiler_filter_media_explain
profiler_filter_networking_explain
onboarding_redesign_tou_body_two
nova_onboarding_tou_body_line_2
onboarding_preferences_dialog_title
onboarding_preferences_dialog_usage_data_description_2
onboarding_welcome_to_firefox
onboarding_redesign_tou_body_three
onboarding_redesign_sync_title
nova_onboarding_tou_body_line_3
nova_onboarding_notifications_title
nova_onboarding_notifications_subtitle
addon_ga_message_body
preferences_usage_data_description_1
studies_description_4
remote_improvements_description
nimbus_notification_default_browser_title
nimbus_notification_default_browser_text
nimbus_survey_message_text
ip_protection_location_fastest_description
inactive_tabs_auto_close_message_description
default_browser_experiment_card_text
micro_survey_prompt_title
likert_scale_option_7
likert_scale_option_i_plan_to_keep_using
microsurvey_prompt_printing_title
microsurvey_prompt_search_title
microsurvey_prompt_sync_title
microsurvey_survey_printing_title
microsurvey_homepage_title
microsurvey_search_title
microsurvey_sync_title
microsurvey_describe_your_experience_title
microsurvey_app_icon_content_description
certificate_warning_homepage_card_hca1_title
certificate_warning_homepage_card_hcr1_message
certificate_warning_homepage_card_hcw2_message
certificate_warning_homepage_card_hcw3_title
certificate_warning_homepage_card_hcw3_message
certificate_warning_push_notification_pnw2_title
firefox_labs_title
privacy_notice_updated_homepage_message
'''.split())
PREVIEW_ICONS = {'ic_retro_2004', 'ic_pixelated', 'ic_cuddling', 'ic_pride',
                 'ic_flaming', 'ic_minimal', 'ic_momo', 'ic_cool'}
ILLUSTRATIONS = {'ic_onboarding_welcome', 'firefox_as_default_banner_illustration'}
RELEASES_URL = 'https://github.com/okedokii/cifrolis/releases'
STRING = re.compile(r'(<string\b[^>]*\bname="([^"]+)"[^>]*>)(.*?)(</string>)', re.S)
# Names embedded in CJK sentences and words with localized inflections must
# also be matched. Restrict changes to explicitly classified resource keys.
# Do not match the host or query value of an actual Firefox URL.
BRAND_WORD = re.compile(
    r'(?<![./@])(?:Firefox Daylight|Firefox Fenix|Firefox|'
    r'Firefoks(?:owi|ie|em|ów|a|u)?|Файрфокс|Фаерфокс|'
    r'فايرفوكس|فایرفاکس|फ़ायरफ़ॉक्स)(?!\.[A-Za-z0-9]|[/@])',
    re.I,
)
# These are references to external products, services, URLs or Mozilla's
# actual marketing campaigns/terms. Renaming them would mislead users.
EXTERNAL_TEXT_KEYS = frozenset('''
onboarding_redesign_tou_body_one_link_text
nova_onboarding_tou_body_line_1
nova_onboarding_tou_body_line_1_link_text
onboarding_marketing_redesign_title
onboarding_marketing_redesign_opt_out_checkbox
onboarding_marketing_body_1
nova_onboarding_marketing_body
nova_onboarding_marketing_body_2
nova_onboarding_marketing_body_3
nova_onboarding_marketing_body_4
nova_onboarding_marketing_body_5
nova_onboarding_marketing_body_6
nova_onboarding_marketing_body_7
nova_onboarding_marketing_body_line_two
nova_onboarding_marketing_body_line_three
nova_onboarding_marketing_primary_button_text
preferences_marketing_data_description_4
nova_onboarding_sync_pairing_body
pair_instructions_2
sign_in_instructions
sign_in_create_account_text
fxa_received_tab_channel_description
sync_connect_device_dialog
sync_send_tab_empty_state_description
synced_tabs_no_tabs
search_add_custom_engine_suggest_string_example_2
firefox_suggest_header
firefox_suggest_online_header
preference_search_address_bar_fx_suggest
preference_search_learn_about_fx_suggest
preferences_debug_settings_fxsuggest
'''.split())
AUDIT_WORD = re.compile(
    r'Firefox|Firefoks|Файрфокс|Фаерфокс|فايرفوكس|فایرفاکس|फ़ायरफ़ॉक्स',
    re.I,
)


def audit_strings(text):
    """Report unclassified or incompletely replaced product names."""
    for entry in ET.fromstring(text).findall('string'):
        key = entry.get('name')
        value = ''.join(entry.itertext())
        if key not in EXTERNAL_TEXT_KEYS and AUDIT_WORD.search(value):
            yield key, value


# Keep the translation, placeholders, comments and XML escaping intact.
def rebrand_strings(text):
    def edit(match):
        start, key, value, end = match.groups()
        if key in ('app_name', 'app_name_firefox', 'firefox'):
            if AUDIT_WORD.search(value):
                value = BRAND
        elif key in TEXT_KEYS:
            value = BRAND_WORD.sub(BRAND, value)
        if key in ('sent_from_firefox_template', 'sent_from_firefox_template_short'):
            value = value.replace(' 🦊', '').replace('🦊', '')
        return start + value + end
    # Do not rewrite disabled example resources in XML comments.
    pieces = re.split(r'(<!--.*?-->)', text, flags=re.S)
    return ''.join(piece if piece.startswith('<!--') else STRING.sub(edit, piece)
                   for piece in pieces)


def centered(logo, size, fraction=0.9):
    canvas = Image.new('RGBA', size)
    image = logo.copy()
    image.thumbnail(tuple(max(1, round(d * fraction)) for d in size),
                    Image.Resampling.LANCZOS)
    canvas.alpha_composite(image, ((size[0] - image.width) // 2,
                                   (size[1] - image.height) // 2))
    return canvas


def wordmark(logo, size, private=False, with_logo=False):
    canvas = Image.new('RGBA', size)
    width, height = size
    left = 0
    if with_logo:
        side = min(height, max(1, width // 4))
        canvas.alpha_composite(centered(logo, (side, side)), (0, (height - side) // 2))
        left = side + max(1, width // 40)
    draw = ImageDraw.Draw(canvas)
    font_size = max(1, int(height * 0.75))
    color = 'white' if private else '#15141a'
    while True:
        font = ImageFont.truetype(FONT, font_size)
        box = draw.textbbox((0, 0), BRAND, font=font)
        if box[2] - box[0] <= width - left and box[3] - box[1] <= height:
            break
        if font_size == 1:
            break
        font_size -= 1
    x = left + (width - left - (box[2] - box[0])) // 2 - box[0]
    y = (height - (box[3] - box[1])) // 2 - box[1]
    draw.text((x, y), BRAND, fill=color, font=font)
    return canvas


def vector_xml(original, artwork, monochrome=False):
    """Keep vector resource type and intrinsic size for Compose callers."""
    root = ET.fromstring(original)
    if root.tag != 'vector':
        raise ValueError('Expected vector drawable')
    width, height = artwork.size
    # Group contiguous pixel runs by palette color to keep XML compact.
    # This preserves the existing logo in vector-only Android resources.
    if monochrome:
        mask = artwork.getchannel('A')
        pixels = [(255, 255, 255, 255 if a >= 96 else 0) for a in mask.getdata()]
    else:
        pixels = list(artwork.quantize(colors=64, method=Image.Quantize.FASTOCTREE)
                      .convert('RGBA').getdata())
    paths = defaultdict(list)
    for y in range(height):
        x = 0
        while x < width:
            color = pixels[y * width + x]
            end = x + 1
            while end < width and pixels[y * width + end] == color:
                end += 1
            if color[3] >= 16:
                paths[color].append(f'M{x},{y}h{end-x}v1h{x-end}z')
            x = end
    parts = ['<?xml version="1.0" encoding="utf-8"?>',
             '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
             f'    android:width="{root.attrib[ANDROID+"width"]}"',
             f'    android:height="{root.attrib[ANDROID+"height"]}"',
             f'    android:viewportWidth="{width}" android:viewportHeight="{height}">']
    for (r, g, b, a), runs in paths.items():
        for offset in range(0, len(runs), 100):
            data = ''.join(runs[offset:offset+100])
            parts.append(f'    <path android:fillColor="#{a:02x}{r:02x}{g:02x}{b:02x}"'
                         f' android:pathData="{data}"/>')
    parts.append('</vector>')
    return '\n'.join(parts) + '\n'


def monochrome_vector(original, name):
    """Use the approved monochrome emblem, with Android's original dimensions."""
    svg_bytes = (ROOT / 'branding/logo-monochrome.svg').read_bytes()
    if hashlib.sha256(svg_bytes).hexdigest() != MONO_SHA256:
        raise ValueError('Monochrome logo checksum mismatch')
    svg = ET.fromstring(svg_bytes)
    path = svg.find('{http://www.w3.org/2000/svg}path')
    if svg.get('viewBox') != '0 0 256 256' or path is None:
        raise ValueError('Unexpected monochrome emblem format')
    root = ET.fromstring(original)
    if root.tag != 'vector':
        raise ValueError('Expected vector drawable')
    width = root.attrib[ANDROID + 'width']
    height = root.attrib[ANDROID + 'height']
    # Preserve the upstream splash/theme color so it remains visible in both
    # themes; the notification and themed launcher use the white alpha mask.
    color = '@color/fx_mobile_tertiary' if name == 'ic_splash_logo' else '#ffffffff'
    scale = 0.92 if name == 'ic_status_logo' else 0.58
    offset = 128 * (1 - scale)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
        f'    android:width="{width}" android:height="{height}"\n'
        '    android:viewportWidth="256" android:viewportHeight="256">\n'
        f'    <group android:scaleX="{scale}" android:scaleY="{scale}"\n'
        f'        android:translateX="{offset:.3f}" android:translateY="{offset:.3f}">\n'
        f'        <path android:fillColor="{color}" android:fillType="evenOdd"\n'
        f'            android:pathData="{path.attrib["d"]}"/>\n'
        '    </group>\n'
        '</vector>\n'
    )


def replace_once(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f'Unexpected branding hook: {path}')
    path.write_text(text.replace(old, new))


def install_gecko_branding(source_root, logo):
    """Use Gecko's own Android branding resources, never change protocol IDs."""
    base = source_root / 'mobile/android/branding'
    changed = []
    for variant in ('official', 'unofficial'):
        root = base / variant
        for filename, keys in (
            ('brand.ftl', ('-brand-short-name', '-brand-full-name', '-brand-product-name')),
            ('brand.properties', ('brandShortName', 'brandFullName')),
        ):
            path = root / 'locales/en-US' / filename
            text = path.read_text()
            for key in keys:
                text, count = re.subn(r'^(' + re.escape(key) + r'[ \t]*=[ \t]*).+$',
                                      lambda m: m[1] + BRAND, text, flags=re.M)
                if count != 1:
                    raise ValueError(f'Missing Gecko branding key {key}: {path}')
            path.write_text(text)
            changed.append(path)
        # Keep vendor Mozilla, application ID, user-agent and configure settings.
        for filename in ('about.png', 'favicon32.png', 'favicon64.png'):
            path = root / 'content' / filename
            with Image.open(path) as old:
                size = old.size
            centered(logo, size).save(path)
            changed.append(path)
    return changed


def install(source_root):
    logo_bytes = base64.b64decode(b''.join(
        (ROOT / 'branding/logo.png.b64').read_bytes().split()), validate=True)
    if hashlib.sha256(logo_bytes).hexdigest() != LOGO_SHA256:
        raise ValueError('Selected logo checksum mismatch')
    logo = Image.open(BytesIO(logo_bytes)).convert('RGBA')
    app = source_root / 'mobile/android/fenix/app'
    main = app / 'src/main/res'
    release = app / 'src/release/res'
    if not (main / 'values/strings.xml').is_file():
        raise ValueError('Missing Fenix resources')
    if not (release / 'values/static_strings.xml').is_file():
        raise ValueError('Missing release branding resources')
    manifest = ET.parse(app / 'src/main/AndroidManifest.xml')
    application = manifest.getroot().find('application')
    if application is None or application.get(ANDROID+'icon') != '@mipmap/ic_launcher':
        raise ValueError('Unexpected default launcher; review upstream branding')
    # Preserve every alias and its resource ID. Updating the original resources
    # also covers existing shortcuts, the icon picker, and themed launcher icons.
    changed = []
    for res in (main, release):
        for path in sorted(res.glob('values*/*.xml')):
            original = path.read_text()
            updated = rebrand_strings(original)
            if updated != original:
                ET.fromstring(updated)
                path.write_text(updated)
                changed.append(path)
        for path in sorted(res.glob('drawable*/*')):
            name = path.stem
            is_foreground = (name.startswith('ic_launcher_foreground')
                             and 'private' not in name)
            is_mono = name in ('ic_launcher_monochrome', 'ic_status_logo', 'ic_splash_logo')
            is_wordmark = name.startswith(('ic_wordmark_text_', 'ic_logo_wordmark_'))
            is_logo = (name in ('ic_firefox', 'ic_splash_logo', 'ic_wordmark_logo',
                                'expressive_firefox') or name in PREVIEW_ICONS
                       or name in ILLUSTRATIONS)
            if not (is_foreground or is_mono or is_wordmark or is_logo):
                continue
            if path.suffix == '.xml':
                original = path.read_text()
                element = ET.fromstring(original)
                # The night-mode inset references an already branded bitmap.
                if element.tag != 'vector':
                    if name == 'ic_logo_wordmark_normal' and element.tag == 'inset':
                        continue
                    raise ValueError(f'Unsupported branding drawable: {path}')
                if is_mono:
                    path.write_text(monochrome_vector(original, name))
                    changed.append(path)
                    continue
                w = float(element.attrib[ANDROID+'viewportWidth'])
                h = float(element.attrib[ANDROID+'viewportHeight'])
                size = (max(1, round(96*w/max(w,h))), max(1, round(96*h/max(w,h))))
                if is_wordmark:
                    art = wordmark(logo, size, 'private' in name,
                                   name.startswith('ic_logo_wordmark_'))
                else:
                    fraction = 0.58 if is_foreground else 0.95
                    art = centered(logo, size, fraction)
                    if 'pixelated' in name:
                        small = art.resize((max(1, size[0] // 5), max(1, size[1] // 5)),
                                           Image.Resampling.NEAREST)
                        art = small.resize(size, Image.Resampling.NEAREST)
                    elif 'minimal' in name:
                        alpha = art.getchannel('A')
                        art = ImageOps.grayscale(art).convert('RGBA')
                        art.putalpha(alpha)
                path.write_text(vector_xml(original, art, is_mono))
            elif path.suffix.lower() in ('.png', '.webp'):
                with Image.open(path) as old:
                    size = old.size
                if is_wordmark:
                    art = wordmark(logo, size, 'private' in name,
                                   name.startswith('ic_logo_wordmark_'))
                else:
                    art = centered(logo, size)
                art.save(path, lossless=True) if path.suffix == '.webp' else art.save(path)
            else:
                raise ValueError(f'Unsupported branding asset: {path}')
            changed.append(path)
        for path in sorted(res.glob('mipmap*/*')):
            if (path.stem.startswith('ic_launcher') and 'private' not in path.stem
                    and path.suffix.lower() in ('.png', '.webp')):
                with Image.open(path) as old:
                    size = old.size
                art = centered(logo, size)
                art.save(path, lossless=True) if path.suffix == '.webp' else art.save(path)
                changed.append(path)
    # Preserve the manager's API and settings. Only the production branding
    # inputs change; remote experiments cannot override the name or store URL.
    java = app / 'src/main/java/org/mozilla/fenix'
    core = java / 'components/Core.kt'
    replace_once(core, '                templateMessage = templateMessage,',
                 '                templateMessage = context.getString(R.string.sent_from_firefox_template),')
    replace_once(core, '                downloadLink = downloadLink,',
                 f'                downloadLink = "{RELEASES_URL}",')
    changed.append(core)
    about = java / 'settings/about/AboutFragment.kt'
    replace_once(about, '                    SupportUtils.WHATS_NEW_URL,',
                 f'                    "{RELEASES_URL}",')
    changed.append(about)
    # Keep the existing pale default launcher background, aliases and colors.
    colors = release / 'values/colors.xml'
    replace_once(colors, '<color name="ic_launcher_background">@color/photonInk80</color>',
                 '<color name="ic_launcher_background">#F0F3FA</color>')
    changed.append(colors)
    changed.extend(install_gecko_branding(source_root, logo))
    required = {'ic_launcher_foreground.xml', 'ic_launcher_monochrome.xml',
                'ic_status_logo.xml', 'ic_splash_logo.xml', 'ic_wordmark_logo.webp'}
    missing = required - {p.name for p in changed}
    if missing:
        raise ValueError(f'Missing expected branding assets: {sorted(missing)}')
    for path in changed:
        print(f'Branding: {path.relative_to(source_root)}')
    print(f'Updated {len(changed)} files using verified logo {LOGO_SHA256}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    install(parser.parse_args().source_root)
