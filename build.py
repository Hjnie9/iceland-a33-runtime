"""R31T. Compile only public upstream sources on the existing macOS runner."""
from pathlib import Path
import subprocess
import tarfile

fetch=r"""set -euo pipefail
mkdir checkouts
cd checkouts
fetch_tree() {
  git init -q "$1"
  git -C "$1" fetch -q --depth=1 --no-tags "https://github.com/$2.git" "$3"
  git -C "$1" checkout -q --detach FETCH_HEAD
  test "$(git -C "$1" rev-parse HEAD)" = "$3"
  echo "$1 $3"
}
fetch_tree UniXNU-iceland zhangxucheng018/UniXNU-iceland ed9dc17c91cfc994d755c8bc76c2de70aed3c20d
fetch_tree UniXNU zhangxucheng018/UniXNU 2214536fd8e1ce0eb3e9ba71b18be9fe21adfca0
# Public SoC compatibility build. The device feed names a local-only checkout.
fetch_tree UniXNU-sm8850-common KMUIPRO/UniXNU-sm8850-common 6eb6d2e5fa6d14778b44339929d28471a51eef1b
fetch_tree UniXNU-sheng UniXNU/UniXNU-sheng 57c106525f340cb869d4f6f98501bc7a1fcbc054
fetch_tree uefi-iceland KMUIPRO/uefi-iceland 8af5865329ce3cb811192975bac5ffb09ed0efcc
git -C UniXNU submodule update --init --recursive --depth 1 --jobs 4
git -C UniXNU-sheng submodule update --init --depth 1 --jobs 4"""
host=r"""set -euo pipefail
if test -d /Applications/Xcode_26.6.app; then
  export DEVELOPER_DIR=/Applications/Xcode_26.6.app/Contents/Developer
  echo "Using $DEVELOPER_DIR"
fi
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
python3 -V
for formula in llvm lld; do
  test -d "$(brew --prefix "$formula")/bin" || brew install "$formula"
done
for tool in ninja cmake unifdef; do
  command -v "$tool" || brew install "$tool"
done
cd checkouts/UniXNU
set -euo pipefail
if ! xcrun clang++ -fsyntax-only -Werror -Wno-unused-but-set-global -x c++ /dev/null >/dev/null 2>&1; then
  # Only filter a diagnostic suppression that this Xcode driver cannot parse.
  export CCC_OVERRIDE_OPTIONS='#x-Wno-unused-but-set-global'
  xcrun clang++ -fsyntax-only -Werror -Wno-unused-but-set-global -x c++ /dev/null
fi
./unixnu defconfig iceland_macos_defconfig -D ../UniXNU-iceland
./unixnu build kernel -D ../UniXNU-iceland --uefi ../uefi-iceland --skip-prelink -j "$(sysctl -n hw.ncpu)"
"""
report=r"""set -eu
out=checkouts/UniXNU/out/iceland/macos-27.3-26C5035r/iceland_macos
if test -d "$out/logs"; then
  for f in "$out/logs"/*.log; do
    test -f "$f" || continue
    echo "== $(basename "$f")"
    grep -m 3 -E 'error:|^FATAL:|^AssertionError|^Traceback' "$f" | cut -c1-360 || true
    tail -n 4 "$f" | cut -c1-350
  done
  find "$out/tree/build" -name '*.o' | wc -l
  find "$out/tree/build" -name 'lib*.a' | head -n 30
fi
git -C checkouts/UniXNU-iceland diff --stat HEAD"""
if __name__ == '__main__':
    subprocess.run(['bash', '-c', fetch], check=True)
    build = subprocess.run(['bash', '-c', host])
    result = subprocess.run(['bash', '-c', report], stdout=subprocess.PIPE)
    print(result.stdout.decode(errors='replace'), flush=True)
    if build.returncode:
        raise SystemExit(build.returncode)
    result.check_returncode()
    Path('stages.txt').write_bytes(result.stdout)
    with tarfile.open('runtime.tar.gz', 'w:gz') as archive:
        archive.add('stages.txt')
