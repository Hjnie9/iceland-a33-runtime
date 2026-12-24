"""Package the Iris result for the existing Build macOS components workflow."""
import subprocess
import sys
import tarfile

subprocess.run([sys.executable, 'build_iris.py'], cwd='iris', check=True)
with tarfile.open('runtime.tar.gz', 'w:gz') as archive:
    archive.add('iris/IcelandVideoService.zip', arcname='IcelandVideoService.zip')
