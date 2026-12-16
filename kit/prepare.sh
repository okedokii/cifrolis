#!/usr/bin/env bash
set -euo pipefail
SCRIPT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
source "$SCRIPT_ROOT/env.sh"
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
for command_name in python3 curl tar xz zstd patch make gcc g++ perl m4 nasm pkg-config node; do
    command -v "$command_name" >/dev/null
done
mkdir -p "$FIREFOX_BUILD_ROOT" "$MOZBUILD_STATE_PATH" "$GRADLE_USER_HOME" "$CARGO_HOME" "$RUSTUP_HOME" "$FIREFOX_BUILD_ROOT/logs"
python3 "$SCRIPT_ROOT/../ci/source_manifest.py"
python3 "$SCRIPT_ROOT/scripts/fetch-and-patch.py"
# Gradle's daemon JDK is part of the verified upstream source.
python3 - "$FIREFOX_SOURCE_DIR" "$JAVA_HOME" <<'PY'
from pathlib import Path
import re
import subprocess
import sys
source, java = map(Path, sys.argv[1:])
props = source / "gradle/gradle-daemon-jvm.properties"
required = 17
if props.is_file():
    matches = re.findall(r"^toolchainVersion=(\d+)\s*$", props.read_text(), re.M)
    if len(matches) != 1:
        raise ValueError("Cannot determine upstream Gradle JDK")
    required = int(matches[0])
actual = subprocess.check_output([str(java / "bin/javac"), "-version"], stderr=subprocess.STDOUT, text=True)
print(actual, end="")
if not re.search(rf"\bjavac {required}(?:\.|\s|$)", actual):
    raise ValueError(f"Upstream requires JDK {required}")
PY
RUSTUP_TOOLCHAIN=$(python3 "$SCRIPT_ROOT/../ci/rust_toolchain.py" "$FIREFOX_SOURCE_DIR")
export RUSTUP_TOOLCHAIN
if [[ ! -x "$FIREFOX_BUILD_ROOT/verify-venv/bin/python" ]]; then
    python3 -m venv "$FIREFOX_BUILD_ROOT/verify-venv"
fi
"$FIREFOX_BUILD_ROOT/verify-venv/bin/python" -m pip install 'cryptography==50.0.2' 'Pillow==13.0.0'
"$FIREFOX_BUILD_ROOT/verify-venv/bin/python" "$SCRIPT_ROOT/scripts/install_branding.py" --source-root "$FIREFOX_SOURCE_DIR"
"$FIREFOX_BUILD_ROOT/verify-venv/bin/python" "$SCRIPT_ROOT/scripts/inject_certificates.py" \
    --cert-dir "$SCRIPT_ROOT/certs" --source-root "$FIREFOX_SOURCE_DIR" --apply \
    > "$FIREFOX_BUILD_ROOT/logs/source-certificates.json"
python3 "$SCRIPT_ROOT/../ci/versioning.py"
cp -- "$SCRIPT_ROOT/mozconfig" "$MOZCONFIG"
cd "$FIREFOX_SOURCE_DIR"
./mach python "$SCRIPT_ROOT/scripts/bootstrap-minimal.py"
if [[ ! -x "$MOZBUILD_STATE_PATH/cbindgen/bin/cbindgen" ]]; then
    cargo install cbindgen --version 0.29.4 --locked --jobs 2 --root "$MOZBUILD_STATE_PATH/cbindgen"
fi
"$MOZBUILD_STATE_PATH/cbindgen/bin/cbindgen" --version
./mach configure > "$FIREFOX_BUILD_ROOT/logs/configure.log" 2>&1
printf '%s\n' 'Preparation and configure completed. Next: ./build.sh'
