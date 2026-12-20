"""Build only the open components of the iceland macOS runtime on a clean Mac."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile

pins = {
    'UniXNU-sheng': '639d6a008625ea9c47c5f1f59cc43bbc1641c5fb',
    'Ath12kWifi': '61c3fac122ccfdc54c4adc70eae93c545918928c',
    'QcaBluetooth': 'a47409377c4f150fa8a92e5c6199a1c9bb376e2b',
}
root = Path.cwd()
dist = root/'output'
notices = dist/'notices'
notices.mkdir(parents=True)
py = sys.executable

def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def check(cond, reason):
    if not cond:
        raise ValueError(reason)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


for project, pin in pins.items():
    src = root/project
    run('git','init','-q',src)
    run('git','-C',src,'fetch','--quiet','--depth=1','https://github.com/UniXNU/'+project+'.git',pin)
    run('git','-C',src,'checkout','--quiet','--detach','FETCH_HEAD')
    check(subprocess.check_output(['git','-C',src,'rev-parse','HEAD'],text=True).strip()==pin,project)
    for f in (*src.glob('LICENSE*'), *src.glob('LICENSES/*'), *src.glob('COPYING*')):
        if f.is_file() and not f.is_symlink():
            shutil.copyfile(f,notices/(project+'-'+f.name))

sheng = root/'UniXNU-sheng'
qca = root/'QcaBluetooth'
ath = root/'Ath12kWifi'
run(py,sheng/'scripts/build-sheng-audio-hal.py',root/'audio','arm64e-apple-macos27.0')
shutil.copytree(root/'audio/ShengAudio.driver',dist/'ShengAudio.driver')
bt = root/'bt'
for script in ('build-bluetool.py','build-type0.py'):
    run(py,qca/'tools'/script,'--output',bt,'--os','macos27')
for name in ('BlueTool','QcaBTType0.dylib','com.apple.BlueTool.plist'):
    shutil.copy2(bt/name,dist/name)

# The userspace target needs only the supplicant release from the lock.
# Leave the archive digest and the adapter's per-source checks in place.
fetch = ath/'tools/fetch-sources.py'
source = fetch.read_text()
selection = 'for name in ("linux", "freebsd")'
check(source.count(selection)==1,'source selection changed')
fetch.write_text(source.replace(selection,'for name in ()'))
lock = json.loads((ath/'tools/source-lock.json').read_text())['supplicant']
check(lock['sha256']=='08e23937e16d0155e55cab2b51f51fbe10d80a1aa91c4e15442645059b737ef6','version')
deps = ath/'deps'
deps.mkdir(exist_ok=True)
archive = deps/lock['archive']
for url in (lock['url'],'https://w1.fi/releases/'+archive.name,'https://distfiles.macports.org/wpa_supplicant/'+archive.name):
    result = subprocess.run(['curl','-fsSL','--proto','=https','--proto-redir','=https','--max-time','65','--retry','1',url,'-o',archive])
    if not result.returncode and digest(archive)==lock['sha256']:
        break
else:
    raise RuntimeError('No matching release archive')
run(py,fetch)
tar = deps/lock['directory']
for name in ('COPYING','README','wpa_supplicant/README'):
    if (tar/name).is_file():
        shutil.copyfile(tar/name,notices/('wpa-'+name.replace('/','-')))
run(py,ath/'tools/build-supplicant.py','--target','macos','--jobs','3')
wireless = dist/'unixnu-wpa_supplicant'
shutil.copy2(ath/'out/wpa-macos/bin/wpa_supplicant',wireless)
ent = root/'empty.plist'
ent.write_bytes(plistlib.dumps({}))
run('codesign','--force','--sign','-','--pagesize','4096','--identifier',
    'org.unixnu.wifi.supplicant','--entitlements',ent,wireless)
checked = {}
for name in ('BlueTool','QcaBTType0.dylib','ShengAudio.driver','unixnu-wpa_supplicant'):
    f = dist/name
    run('codesign','--verify','--strict',f)
    meta = subprocess.run(['codesign','--display','--verbose=4',f],check=True,capture_output=True,text=True)
    cd = re.search(r'^CDHash=([0-9a-f]{40})$',meta.stderr,re.M)
    check(cd,name)
    checked[name] = cd[1]
files = {}
for f in sorted(dist.rglob('*')):
    check(not f.is_symlink(),f)
    if f.is_file():
        files[f.relative_to(dist).as_posix()] = digest(f)
(dist/'manifest.json').write_text(json.dumps(dict(pins=pins,cdhash=checked,sha256=files),indent=2)+'\n')
with tarfile.open('runtime.tar.gz','x:gz') as z:
    for f in sorted(dist.rglob('*')):
        if f.is_file():
            z.add(f,arcname=f.relative_to(dist).as_posix(),recursive=False)
print('Verified',len(checked),'arm64e products')
