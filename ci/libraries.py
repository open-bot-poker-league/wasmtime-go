"""Puts Wasmtime's official C API libraries and headers in build/, or checks them.

    python3 ci/libraries.py            fetch the archives, replace build/
    python3 ci/libraries.py --check    fetch the archives, compare build/ with them

Every archive must have the SHA-256 written here, or nothing is unpacked.
--check changes nothing, and exits 1 if a file in build/ is missing, added or
differs. Written for this copy of wasmtime-go, after upstream's
ci/download-wasmtime.py (see CHANGES.md).
"""

import argparse
import filecmp
import hashlib
import io
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

VERSION = 'v48.0.12'
SOURCE = 'https://github.com/bytecodealliance/wasmtime/releases/download/' + VERSION + '/'

# The folder in build/, the archive, and its SHA-256 as GitHub's release page
# for this version shows it.
ARCHIVES = [
    ('windows-x86_64', 'wasmtime-v48.0.12-x86_64-mingw-c-api.zip',
     'b98947bde6f66abdfac1290d28bf16cb14b2127a6edd390d3fe1b3a9d141d62c'),
    ('linux-x86_64', 'wasmtime-v48.0.12-x86_64-linux-c-api.tar.xz',
     '90dc896b79480ac4725cad43cb2a3b9173eaf7501e3bdae919dc1c285723455c'),
    ('macos-x86_64', 'wasmtime-v48.0.12-x86_64-macos-c-api.tar.xz',
     '6003b71bfc41a1bc9ca327e14c45236206438ff8f2124c0b8a9d5ad8bbbfa3ee'),
    ('linux-aarch64', 'wasmtime-v48.0.12-aarch64-linux-c-api.tar.xz',
     '2c2407ed739838156898a7b07f66ff79785a50ecf05340e942b3ea5f29057423'),
    ('macos-aarch64', 'wasmtime-v48.0.12-aarch64-macos-c-api.tar.xz',
     '68d78134443917d4b57c32c5c899f48a78d0c0916c82f12e448ee52ada45876d'),
]


def fetch(name, want):
    print('fetching', SOURCE + name, flush=True)
    with urllib.request.urlopen(SOURCE + name) as f:
        contents = f.read()
    got = hashlib.sha256(contents).hexdigest()
    if got != want:
        sys.exit(f'{name}: SHA-256 {got}, not {want}')
    return contents


def make(build):
    """Makes the folder build from the archives."""
    with tempfile.TemporaryDirectory() as tmp:
        for folder, name, want in ARCHIVES:
            contents = io.BytesIO(fetch(name, want))
            if name.endswith('.zip'):
                zipfile.ZipFile(contents).extractall(tmp)
            else:
                tarfile.open(fileobj=contents).extractall(tmp, filter='data')
            src = os.path.join(tmp, name.removesuffix('.zip').removesuffix('.tar.xz'))
            os.makedirs(os.path.join(build, folder))
            shutil.copyfile(os.path.join(src, 'lib', 'libwasmtime.a'),
                            os.path.join(build, folder, 'libwasmtime.a'))
            # The headers are the same in every archive but for the features
            # of its platform; upstream takes Linux's.
            if folder == 'linux-x86_64':
                shutil.copytree(os.path.join(src, 'include'), os.path.join(build, 'include'),
                                copy_function=shutil.copyfile)
    # A Go file in each folder keeps "go mod vendor" from leaving it out.
    for folder, _, _ in os.walk(build):
        with open(os.path.join(folder, 'empty.go'), 'w') as f:
            f.write('package %s\n' % os.path.basename(folder).replace('-', '_'))


def files(root):
    return {os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='compare build/ with the archives')
    args = parser.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build = os.path.join(root, 'build')
    with tempfile.TemporaryDirectory() as tmp:
        new = os.path.join(tmp, 'build')
        make(new)
        if not args.check:
            shutil.rmtree(build, ignore_errors=True)
            shutil.copytree(new, build, copy_function=shutil.copyfile)
            print('build/ holds Wasmtime', VERSION)
            return
        have, want = files(build), files(new)
        bad = [f'missing: {f}' for f in sorted(want - have)] + [f'added: {f}' for f in sorted(have - want)]
        bad += [f'differs: {f}' for f in sorted(have & want)
                if not filecmp.cmp(os.path.join(build, f), os.path.join(new, f), shallow=False)]
        for line in bad:
            print(line)
        if bad:
            sys.exit(1)
        print(f'build/ is Wasmtime {VERSION}: {len(want)} files, all as in the archives')


if __name__ == '__main__':
    main()
