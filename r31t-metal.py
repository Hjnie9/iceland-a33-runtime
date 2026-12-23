"""Build the user-space half of upstream OPD2513 Adreno with pinned inputs."""
from pathlib import Path
import json
import os
import runpy
import subprocess
import tarfile
def shell(cmd):
    subprocess.run(['bash','-euo','pipefail','-c',cmd],check=True)
revision='2214536fd8e1ce0eb3e9ba71b18be9fe21adfca0'
if Path('/Applications/Xcode_26.6.app').exists():
    os.environ['DEVELOPER_DIR']='/Applications/Xcode_26.6.app/Contents/Developer'
shell('''
xcodebuild -version
git init -q core
git -C core fetch -q --no-tags --depth 1 https://github.com/zhangxucheng018/UniXNU.git '''+revision+'''
git -C core checkout -q --detach FETCH_HEAD
git -C core submodule update --init --recursive --depth 1 --jobs 4
for pkg in llvm bison flex glslang ninja pkgconf shaderc spirv-tools; do
  if ! brew list --versions "$pkg" >/dev/null; then brew install "$pkg"; fi
done
glslc --version
spirv-val --version
rustup toolchain install 1.98.0 --profile minimal --component rust-src
cargo +1.98.0 --version
''')
os.environ['PATH']='/opt/homebrew/opt/bison/bin:/opt/homebrew/opt/flex/bin:'+os.environ['PATH']
os.chdir('core')
runtime=runpy.run_path('scripts/build-boot-runtime.py')
work=Path('out/public-metal').resolve()
work.mkdir(parents=True,exist_ok=True)
plugin=runtime['build_plugin']('macos27')
# Full IPSW-specific priming list is supplied at payload preparation.
base=work/'base.bin'
runtime['script']('make-gpu-addon.py','--publish','--no-daemon','--prefix','GPUBundles',base,
                  env=dict(os.environ,ADRENO_PLUGIN_DIR=str(plugin)))
addon=runtime['build_boot_shims'](work,base)
hashes=runtime['addon_hashes'](addon,work/'signed-addon')
assert hashes
(work/'contents.json').write_text(json.dumps(dict(core=revision,cdhashes=hashes),indent=2))
with tarfile.open('../metal.tar.gz','w:gz') as t:
    t.add(addon,arcname='upstream.gpuaddon')
    t.add(plugin/'NativeAdrenoMetal.bundle',arcname='NativeAdrenoMetal.bundle')
    t.add(plugin/'trust.json',arcname='trust.json')
    t.add(work/'contents.json',arcname='contents.json')
