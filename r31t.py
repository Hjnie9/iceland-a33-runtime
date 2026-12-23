"""R31T-QUIET. Suppress all boot audio and enable the built-in speakers only after console login."""
from pathlib import Path
import hashlib
import json
import subprocess
import tarfile

fetch=r"""set -euo pipefail
mkdir checkouts
cd checkouts
git_retry() {
  local delay
  for delay in 3 8 15; do
    if git "$@"; then return 0; fi
    echo "Retrying source transfer in $delay seconds" >&2
    sleep "$delay"
  done
  git "$@"
}
fetch_tree() {
  git init -q "$1"
  git_retry -C "$1" fetch -q --depth=1 --no-tags "https://github.com/$2.git" "$3"
  git -C "$1" checkout -q --detach FETCH_HEAD
  test "$(git -C "$1" rev-parse HEAD)" = "$3"
  echo "$1 $3"
}
fetch_tree UniXNU-iceland zhangxucheng018/UniXNU-iceland ed9dc17c91cfc994d755c8bc76c2de70aed3c20d
fetch_tree UniXNU zhangxucheng018/UniXNU 2214536fd8e1ce0eb3e9ba71b18be9fe21adfca0
# The author's core predates the four scheduling headers required by the board.
fetch_tree GopFramebuffer UniXNU/GopFramebuffer 53f49cd506aa8e07adcfda22a620a2c70671e5b6
fetch_tree IOHIDFamily apple-oss-distributions/IOHIDFamily e31e90a24c27ad6cbe981650d12a1a4124065b03
# Public SoC compatibility build. The device feed names a local-only checkout.
fetch_tree UniXNU-sm8850-common KMUIPRO/UniXNU-sm8850-common 6eb6d2e5fa6d14778b44339929d28471a51eef1b
fetch_tree UniXNU-sheng UniXNU/UniXNU-sheng 57c106525f340cb869d4f6f98501bc7a1fcbc054
fetch_tree uefi-iceland KMUIPRO/uefi-iceland 8af5865329ce3cb811192975bac5ffb09ed0efcc
git_retry -C UniXNU submodule update --init --recursive --depth 1 --jobs 4
git_retry -C UniXNU-sheng submodule update --init --depth 1 --jobs 4
# Use the last upstream scan layout that fits Iceland's request. The
# current sheng version reads 128 records and trips the board's static_assert.
git_retry -C UniXNU-sheng fetch -q --no-tags --depth=1 https://github.com/UniXNU/UniXNU-sheng.git a8809a761b5286da0d5fc698b43e1ea4090cfeaf
git -C UniXNU-sheng show FETCH_HEAD:package/WifiScan.h > UniXNU-sheng/package/WifiScan.h
test "$(git hash-object UniXNU-sheng/package/WifiScan.h)" = 2460cc0d64287b0bb3f35bec983c40b45aacd16a
# Use the matching upstream ABI for the prebuilt driver objects and network adapter.
git_retry -C UniXNU-sheng/drivers/Ath12kWifi fetch -q --no-tags --depth=1 https://github.com/UniXNU/Ath12kWifi.git f087c7ddac07e945f20d199dbaf6c95c6db3346a
git -C UniXNU-sheng/drivers/Ath12kWifi checkout -q --detach FETCH_HEAD
git -C UniXNU-sheng config --local submodule.drivers/Ath12kWifi.update none
grep '^#define NW_WIFI_SCAN_FREQUENCIES_MAX 32' UniXNU-sheng/drivers/Ath12kWifi/include/nw_abi.h
# The board uses ArmCpu's 56-byte sleep contract and implements the XNU sleep hook.
git_retry -C UniXNU/drivers/ArmCpu fetch -q --no-tags --depth=1 https://github.com/UniXNU/ArmCpu.git 60d4145b8f8816ecc006362189d57dea6afe65ab
git -C UniXNU/drivers/ArmCpu checkout -q --detach FETCH_HEAD
git -C UniXNU config --local submodule.drivers/ArmCpu.update none
grep -F 'ARMCPU_SLEEP_BOARD_SIZE 56u' UniXNU/drivers/ArmCpu/ArmCpuSleep.h
# Pin the last upstream Adreno with nudgePreemptYield before the Sheng-only sched hook.
git_retry -C UniXNU/drivers/Adreno740 fetch -q --no-tags --depth=1 https://github.com/UniXNU/Adreno740.git a8a41de8c65c903887083ad7e02ef2b69ab8cbde
git -C UniXNU/drivers/Adreno740 checkout -q --detach FETCH_HEAD
git -C UniXNU config --local submodule.drivers/Adreno740.update none
test "$(git -C UniXNU/drivers/Adreno740 rev-parse HEAD)" = a8a41de8c65c903887083ad7e02ef2b69ab8cbde
grep -F nudgePreemptYield UniXNU/drivers/Adreno740/NativeAdrenoRing.h
cd UniXNU-iceland
git apply --index ../../r31t-smmu-abi.patch
git apply --index ../../r31t-quiet.patch
echo 'aa86c99a5e86f7b116d88e0ab59fd4878a177cfbf4fe860b772c1568244eb9a0  package/audio/IcelandAudioProbe.cpp' | shasum -a 256 -c -
cp ../../iceland-smp-affinity2.patch patches/xnu-12377/
echo iceland-smp-affinity2.patch >> patches/xnu-12377/series
# Take only stack.c from the sheng checkout already pinned above. Its XNU hunk
# owns the stack alignment variable, so remove the board's duplicate definition.
python3 - <<'STACKPATCH'
from pathlib import Path
import hashlib
root = Path('patches/xnu-12377')
source = (Path('../UniXNU-sheng') / root / 'zzzz-sheng-ipados27-bringup.patch').read_bytes()
start = source.index(b'diff --git a/osfmk/kern/stack.c b/osfmk/kern/stack.c')
hunk = source[start:source.index(b'diff --git ', start+12)]
assert hashlib.sha256(hunk).hexdigest() == 'b2840ab711b1f88b60db4f51711765a60c5432b684f5d1e6c213193fef95209c'
board = root / 'iceland-board-ufs-pac.patch'
old = board.read_bytes()
assert hashlib.sha256(old).hexdigest() == '328c0f60218e9ad375d1f3f9d6d80943ecd955ef8e14058975aa24841115ee80'
prefix = b'+const unsigned int unixnu_kernel_stack_shift = 14;'
assert old.count(prefix) == 1
board.write_bytes(old.replace(prefix,b'+/* stack.c publishes the actual kernel stack allocation alignment. */'))
(root / 'iceland-stack-align.patch').write_bytes(hunk)
with (root / 'series').open('a') as out:
    out.write('iceland-stack-align.patch\n')
print('R31T-QUIET sheng stack.c patch staged', flush=True)
STACKPATCH
git add -- patches/xnu-12377/iceland-smp-affinity2.patch patches/xnu-12377/series patches/xnu-12377/iceland-stack-align.patch patches/xnu-12377/iceland-board-ufs-pac.patch
test "$(git diff --cached --name-only | wc -l | tr -d ' ')" = 6
echo 'ef3ecbe125eb0fc5ede40b965f79fe2a1294dfbd65eb25b610f24cc25f91455c  package/build-iceland-adreno840.py' | shasum -a 256 -c -
echo '11040e876736434bf14fad1f70771d60b611decf5601b91b136784c74be53254  patches/xnu-12377/iceland-smp-affinity2.patch' | shasum -a 256 -c -
git diff --cached --stat"""
host=r"""set -euo pipefail
# Match the Xcode toolchain used for the original R31T kernel.
test -d /Applications/Xcode_26.6.app
export DEVELOPER_DIR=/Applications/Xcode_26.6.app/Contents/Developer
echo "Using $DEVELOPER_DIR"
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
python3 -V
# XNU is built with Xcode. Only host-side archive tools are needed from LLVM.
# The Intel image has versioned LLVM. Never rebuild the full toolchain in CI.
export HOMEBREW_NO_AUTO_UPDATE=1
prefix="$(brew --prefix)"
for llvm_bin in "$prefix"/opt/llvm*/bin; do
  if test -x "$llvm_bin/llvm-objcopy" && test -x "$llvm_bin/llvm-nm"; then
    export PATH="$PATH:$llvm_bin"
    break
  fi
done
for tool in ninja cmake llvm-objcopy llvm-nm; do
  command -v "$tool"
done
command -v unifdef || brew install unifdef
llvm-objcopy --version
export ICELAND_ATH12K_OBJS_DIR="$PWD/inputs/ath12k"
export ICELAND_GPU_FW_DIR="$PWD/inputs/gpu-fw"
export ICELAND_MACOS_SDK="$(xcrun --sdk macosx --show-sdk-path)"
export PYTHONDONTWRITEBYTECODE=1
cd checkouts/UniXNU
set -euo pipefail
if ! xcrun clang++ -fsyntax-only -Werror -Wno-unused-but-set-global -x c++ /dev/null >/dev/null 2>&1; then
  # Only filter a diagnostic suppression that this Xcode driver cannot parse.
  export CCC_OVERRIDE_OPTIONS='#x-Wno-unused-but-set-global +-Wno-error=unknown-warning-option'
  xcrun clang++ -fsyntax-only -Werror -Wno-unused-but-set-global -x c++ /dev/null
fi
# Keep any new optional callbacks zero-initialized, as in the upstream aggregate.
# Apple Clang reports a driver-only warning on the GPU C recipe because upstream
# retains XNU's minimal runtime option in the freestanding C command. Keep all
# instrumentation flags intact. Change warning severity for that recipe only.
export CCC_OVERRIDE_OPTIONS="${CCC_OVERRIDE_OPTIONS:-#} +-Wno-error=missing-field-initializers"
export R31T_PYTHON="$(command -v python3)"
mkdir -p ../../recipe-bin
cat >../../recipe-bin/python3 <<'R31T_RECIPE'
#!/bin/bash
case "$1" in
  */build-iceland-adreno840.py)
    export CCC_OVERRIDE_OPTIONS="$CCC_OVERRIDE_OPTIONS +-Wno-error"
    echo "Using Xcode diagnostic compatibility for the Adreno recipe" >&2
    ;;
esac
exec "$R31T_PYTHON" "$@"
R31T_RECIPE
chmod +x ../../recipe-bin/python3
export PATH="$PWD/../../recipe-bin:$PATH"
./unixnu defconfig iceland_macos_defconfig -D ../UniXNU-iceland
# Import only the single line generated locally by upstream runtime.bind_seed.
# The original seed is not a runner input.
python3 - <<'PY'
from pathlib import Path
import re
path=Path('out/iceland/macos-27.3-26C5035r/iceland_macos/.config')
value=Path('../../seed-setting').read_text('ascii')
assert re.fullmatch(r'CONFIG_XNU_OWNER_DATA_VOLUME_UUID="[0-9A-F-]{36}"', value)
text,count=re.subn(r'^CONFIG_XNU_OWNER_DATA_VOLUME_UUID=.*$',value,path.read_text(),flags=re.M)
assert count==1
path.write_text(text)
PY
./unixnu build kernel -D ../UniXNU-iceland --uefi ../uefi-iceland --local-module "GopFramebuffer=$PWD/../GopFramebuffer" --local-module "refer:IOHIDFamily=$PWD/../IOHIDFamily" --skip-prelink -j "$(sysctl -n hw.ncpu)"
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
# The CPU, SMMU and stack changes were staged before defconfig.
git -C checkouts/UniXNU-iceland diff --exit-code --stat
test "$(git -C checkouts/UniXNU-iceland diff --cached --name-only | wc -l | tr -d ' ')" = 6
test "$(git -C checkouts/UniXNU/drivers/ArmCpu rev-parse HEAD)" = 60d4145b8f8816ecc006362189d57dea6afe65ab
test "$(git -C checkouts/UniXNU/drivers/Adreno740 rev-parse HEAD)" = a8a41de8c65c903887083ad7e02ef2b69ab8cbde
test "$(git -C checkouts/UniXNU-sheng/drivers/Ath12kWifi rev-parse HEAD)" = f087c7ddac07e945f20d199dbaf6c95c6db3346a"""

def stage_inputs():
    inputs = Path('r31t-input.tar')
    raw=inputs.read_bytes()
    assert hashlib.sha256(raw[:-72]).hexdigest() == '8c89bf4d3fc6a0392e424c54c1b9a0cf6a6c87a1fa56de6640a4281da270abff'
    Path('seed-setting').write_bytes(raw[-72:])
    inputs.write_bytes(raw[:-72])
    with tarfile.open(inputs) as src:
        items = src.getmembers()
        assert len(items)==134
        for item in items:
            assert item.isfile() and '..' not in Path(item.name).parts
            assert item.name.startswith(('inputs/', 'checkouts/UniXNU-sheng/drivers/QcomIris/deps/linux/drivers/media/platform/qcom/iris/'))
            output=Path(item.name)
            output.parent.mkdir(exist_ok=True,parents=True)
            with output.open('xb') as f:
                f.write(src.extractfile(item).read())
    inputs.unlink()
    print('Checked firmware and build inputs',flush=True)

def preserve(build, result):
    out = Path('checkouts/UniXNU/out/iceland/macos-27.3-26C5035r/iceland_macos')
    stage = Path('stages.txt')
    stage.write_bytes(result.stdout)
    # Only compiled upstream modules, their diagnostic output and native kernel.
    # No seed, Apple kernelcache, provisioning material, checkout or firmware files.
    members = [stage]
    if out.is_dir():
        members.extend(p for p in (out/'tree/build').rglob('*.a') if p.is_file() and not p.is_symlink())
        members.extend(p for p in (out/'logs').glob('*.log') if p.is_file() and not p.is_symlink())
        if build.returncode==0:
            k=out/'kernel/kernel.macho'
            assert k.is_file() and k.stat().st_size>1000000
            members.append(k)
        for m in ('startup.o.json','IOPlatformExpert.cpo.json'):
            members.extend((out/'tree/build/xnu/ios-obj').rglob(m))
    with tarfile.open('runtime.tar.gz','w:gz',compresslevel=2,dereference=True) as archive:
        manifest={}
        for p in members:
            name=str(p.relative_to(out)) if p!=stage else p.name
            manifest[name]=hashlib.sha256(p.read_bytes()).hexdigest()
            archive.add(p,arcname=name,recursive=False)
        Path('index.json').write_text(json.dumps({'build_exit':build.returncode, 'sha256':manifest},indent=2))
        archive.add('index.json')
    print('compiled files and logs:',len(members),flush=True)

if __name__ == '__main__':
    subprocess.run(['bash', '-c', fetch], check=True)
    stage_inputs()
    build = subprocess.run(['bash', '-c', host])
    if build.returncode:
        # Ask the unmodified last recipe for an independent compiler diagnostic
        # when an earlier archive fails. Preserve the original failing status.
        subprocess.run(['bash', '-c', r"""
            set -eu
            d="$PWD/checkouts/UniXNU-iceland"
            export UNIXNU_DEVICE="$d"
            export ICELAND_GPU_FW_DIR="$PWD/inputs/gpu-fw"
            export CCC_OVERRIDE_OPTIONS='#x-Wno-unused-but-set-global +-Wno-error=unknown-warning-option +-Wno-error'
            export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
            cd checkouts/UniXNU/out/iceland/macos-27.3-26C5035r/iceland_macos/tree
            if test -f ../logs/archive-11-build-iceland-legacy-display.log && ! test -f ../logs/archive-12-build-iceland-adreno840.log; then
                echo "Independent GPU build"
                python3 scripts/build-iceland-adreno840.py --device "$d"
            fi
        """])
    result = subprocess.run(['bash', '-c', report], stdout=subprocess.PIPE)
    print(result.stdout.decode(errors='replace'), flush=True)
    preserve(build,result)
    if build.returncode:
        raise SystemExit(build.returncode)
    result.check_returncode()
