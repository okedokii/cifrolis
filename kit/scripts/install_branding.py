#!/usr/bin/env python3
"""Apply Fennec-style branding using prepared Cifrolis resources."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess

BRAND = 'Цифролис'
BRANDING = Path(__file__).resolve().parents[1] / 'branding'


def replace(path, old, new):
    text = path.read_text()
    path.write_text(text.replace(old, new))


def install(source_root):
    app = source_root / 'mobile/android/fenix/app'
    for path in app.glob('src/*/res/values*/*strings.xml'):
        text = path.read_text()
        path.write_text(text.replace('Firefox Daylight', BRAND).replace('Firefox', BRAND))

    perf = app / 'src/main/java/org/mozilla/fenix/perf'
    replace(perf / 'ProfilerStartDialogFragment.kt',
            'ProfilerSettings.Firefox', 'ProfilerSettings.Cifrolis')
    utils = perf / 'ProfilerUtils.kt'
    text = utils.read_text()
    text = re.sub(r'Firefox\((.*?, .*?)\)', r'Cifrolis(\1)', text)
    utils.write_text(text.replace('firefox_threads', 'cifrolis_threads')
                     .replace('firefox_features', 'cifrolis_features'))

    for path in app.glob('src/main/res/values-v*/styles.xml'):
        replace(path, '@drawable/animated_splash_screen<', '@drawable/splash_screen<')
    shutil.copytree(BRANDING / 'fenix-overlay', app / 'src/release', dirs_exist_ok=True)

    subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', '-p1',
                    '-i', str(BRANDING / 'fenix-disable-sent-from-fx.patch')],
                   cwd=source_root, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    install(parser.parse_args().source_root)
