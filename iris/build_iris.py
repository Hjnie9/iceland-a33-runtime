# SPDX-License-Identifier: BSD-2-Clause-Patent
# Adapted from Erhai userland/video-service/build.py. See LICENSE.erhai.
from pathlib import Path
import plistlib
import subprocess
import zipfile
import hashlib
import struct

name="IcelandVideoService"
identifier="org.iceland.a33.video.service"
factory=name+"CreateInstance"
bundle=Path(name+".bundle")
exe=bundle/"Contents/MacOS"/name
entries=[]
for fourcc,codec in [("avc1","avc"),("hvc1","hevc")]:
    entry=dict(CMClassID="com.apple.videotoolbox.videodecoder",
               CMClassImplementationID=identifier+"."+codec,
               CMClassImplementationName="Iceland Iris "+codec.upper()+" service",
               CMClassImplementationVersion=1,CMExecutableArchitectures=["arm64e"],
               CMFactoryFunction=factory,CMMatchingInfo=dict(VTCodecType=[fourcc],
               VTIsHardwareAccelerated=True,VTRating=300))
    # This host advertises no AVC/HEVC capabilities dictionary. Do not borrow
    # the firmware level, output formats or limits of another SoC.
    assert entry['CMMatchingInfo']['VTRating']<400
    entries.append(entry)
info=dict(CFBundleDevelopmentRegion="en",CFBundleExecutable=name,CFBundleName=name,
          CFBundleIdentifier=identifier,CFBundleInfoDictionaryVersion="6.0",
          CFBundlePackageType="BNDL",CFBundleSupportedPlatforms=["MacOSX"],
          LSMinimumSystemVersion="14.0",CFBundleShortVersionString="1.0",CFBundleVersion="1",
          CMClassImplementations=entries)
exe.parent.mkdir(parents=True)
(bundle/"Contents/Info.plist").write_bytes(plistlib.dumps(info))
cc=["xcrun","clang++","-std=c++17","-O2","-Wall","-Wextra","-Werror","-fno-exceptions","-fno-rtti"]
libs=["-framework","CoreFoundation","-framework","VideoToolbox"]
subprocess.run([*cc,"TestFactory.cpp","-o","check-iris",*libs],check=True)
subprocess.run(["./check-iris"],check=True)
subprocess.run([*cc,"-target","arm64e-apple-macos14.0","-bundle",name+".cpp","-o",exe,*libs],check=True)
subprocess.run(["codesign","--force","--sign","-","--timestamp=none",bundle],check=True)
subprocess.run(["codesign","--verify","--strict","--verbose=2",bundle],check=True)
subprocess.run(["plutil","-lint",bundle/"Contents/Info.plist"],check=True)
magic,cpu,sub,kind=struct.unpack_from("<4I",exe.read_bytes())
assert (magic,cpu,sub & 0xffffff,kind)==(0xfeedfacf,0x100000c,2,8)
assert ("_"+factory) in subprocess.check_output(["xcrun","nm","-gjU",exe],text=True).splitlines()
kit=Path("IcelandVideoService.zip")
with zipfile.ZipFile(kit,"w",compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(bundle.rglob("*")):
        if p.is_file():z.write(p)
    z.write("LICENSE.erhai")
    z.write("IRIS.md")
print("PASS signed arm64e plugin. Staged only.",hashlib.sha256(kit.read_bytes()).hexdigest())
