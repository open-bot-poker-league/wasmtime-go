"""Writes NOTICES.txt and NOTICES-rust.html, or checks them.

    python3 ci/notices.py            write both files
    python3 ci/notices.py --check    make them again and compare, changing nothing

NOTICES.txt has the license texts of the Rust packages that Wasmtime's release
build of the libraries in build/ depends on. The packages are those in Wasmtime's own
Cargo.lock, with the features its release build turns on, for the platforms in
build/. Each text is copied from the package itself. NOTICES-rust.html is the
page that Rust publishes for its standard library, which the libraries hold too.

Needs git and a recent cargo. When the version in ci/libraries.py changes, set
the values below to match and run this again.
"""

import argparse
import glob
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

import libraries

SOURCE = 'https://github.com/bytecodealliance/wasmtime'
COMMIT = '41bebab129cd4beef397c702738ac0685c6b63d1'  # what the tag names

# The features that are on in crates/c-api/cmake/features.cmake.
FEATURES = """profiling wat cache parallel-compilation wasi wasi-http logging coredump addr2line
demangle threads gc gc-drc gc-null async cranelift winch debug-builtins pooling-allocator
component-model component-model-async pulley""".split()

# The folders in build/ and Rust's names for them.
TARGETS = {
    'linux-aarch64': 'aarch64-unknown-linux-gnu',
    'linux-x86_64': 'x86_64-unknown-linux-gnu',
    'macos-aarch64': 'aarch64-apple-darwin',
    'macos-x86_64': 'x86_64-apple-darwin',
    'windows-x86_64': 'x86_64-pc-windows-gnu',
}

# The Rust release that built the libraries: each names it in its text.
RUST = '1.97.0'
RUST_ARCHIVE = f'https://static.rust-lang.org/dist/rustc-{RUST}-x86_64-unknown-linux-gnu.tar.xz'
RUST_SHA256 = '0a8787303c88b018af61b5c53a0c7024d516d175e623eeab35a35eab11dbcad0'
RUST_PAGE = f'rustc-{RUST}-x86_64-unknown-linux-gnu/rustc/share/doc/rust/COPYRIGHT-library.html'

# Packages published without their license text, and where it is: a page of
# their own project with its SHA-256, or another package's files.
ELSEWHERE = {
    'fxprof-processed-profile': ('page',
        ('https://raw.githubusercontent.com/mstange/samply/1b8952b3607299fbdbc38d32cdeec2814bdb87b7/LICENSE-MIT',
         'a59f933e4ae3a569f798c651e3214a3576ce82d25d3d731158def05669dab79f')),
    'ittapi': ('package', 'ittapi-sys-0.4.0', 'LICENSES/BSD-3-Clause.txt'),
    'winapi-x86_64-pc-windows-gnu': ('page',
        ('https://raw.githubusercontent.com/retep998/winapi-rs/0.3.9/LICENSE-MIT',
         'ce7bc3499fee93d5022ef430d5e4201e79a6d9154f3974e42f41349f0569e09b')),
}

# The GPL texts of two packages that may be used under BSD-3-Clause instead,
# as we do.
NOT_CHOSEN = {('ittapi-sys', 'LICENSES/GPL-2.0-only.txt'), ('zstd-sys', 'zstd/COPYING')}

TEXT = re.compile(r'(un)?licen[cs]e|copying|notice|copyright', re.I)


def fetch(url, want):
    with urllib.request.urlopen(url) as f:
        contents = f.read()
    got = hashlib.sha256(contents).hexdigest()
    if got != want:
        sys.exit(f'{url}: SHA-256 {got}, not {want}')
    return contents


def packages(src):
    """The packages from outside Wasmtime: {(name, version): (license, folders in build/)}."""
    found = {}
    for folder, target in TARGETS.items():
        out = subprocess.run(
            ['cargo', 'tree', '--locked', '-p', 'wasmtime-c-api-impl', '--no-default-features',
             '--features', ','.join(FEATURES), '--target', target, '-e', 'normal,no-proc-macro',
             '--prefix', 'none', '--no-dedupe', '-f', '{p}|{l}'],
            cwd=src, check=True, stdout=subprocess.PIPE, text=True).stdout
        for line in out.splitlines():
            package, license = line.removesuffix(' (*)').rsplit('|', 1)
            name, version, *where = package.split()
            if where:  # one of Wasmtime's own, under LICENSE
                continue
            found.setdefault((name, version[1:]), (license, set()))[1].add(folder)
    return found


def texts(folder):
    """The license files in a package's folder: [(path in it, text)]."""
    found = []
    for d, _, names in os.walk(folder):
        for name in names:
            path = os.path.relpath(os.path.join(d, name), folder)
            if name.endswith(('.rs', '.py')) or not (TEXT.match(name) or path.startswith('LICENSES/')):
                continue
            with open(os.path.join(d, name), encoding='utf-8', errors='replace') as f:
                found.append((path, f.read()))
    return sorted(found)


def check_library(found):
    """Every package, and the Rust release, that a library names is one listed."""
    build = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')
    for folder in TARGETS:
        with open(os.path.join(build, folder, 'libwasmtime.a'), 'rb') as f:
            library = f.read()
        named = set(re.findall(rb'index\.crates\.io-[0-9a-f]+[/\\]([A-Za-z0-9_-]+-\d+\.\d+\.\d+[0-9A-Za-z.+-]*)', library))
        listed = {f'{n}-{v}'.encode() for (n, v), (_, on) in found.items() if folder in on}
        if not named or named - listed:
            sys.exit(f'{folder}: the library names packages that are not listed: {sorted(named - listed)}')
        rust = set(re.findall(rb'rustc version (\d+\.\d+\.\d+)', library))
        if rust != {RUST.encode()}:
            sys.exit(f'{folder}: built with Rust {rust}, not {RUST}')


def make():
    with tempfile.TemporaryDirectory() as src:
        subprocess.run(['git', 'clone', '-q', '-c', 'advice.detachedHead=false', '--depth', '1', '-b', libraries.VERSION, SOURCE, src], check=True)
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=src, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()
        if head != COMMIT:
            sys.exit(f'{libraries.VERSION} is {head}, not {COMMIT}')
        found = packages(src)
        check_library(found)
        home = os.environ.get('CARGO_HOME') or os.path.expanduser('~/.cargo')
        numbers, lines = {}, []
        for (name, version), (license, on) in sorted(found.items()):
            folder, = glob.glob(os.path.join(home, 'registry', 'src', '*', f'{name}-{version}'))
            files = [(path, text) for path, text in texts(folder) if (name, path) not in NOT_CHOSEN]
            if not files:
                kind, *rest = ELSEWHERE[name]
                if kind == 'package':
                    of, path = rest
                    folder, = glob.glob(os.path.join(home, 'registry', 'src', '*', of))
                    with open(os.path.join(folder, path), encoding='utf-8') as f:
                        files = [(f'{path} of {of}', f.read())]
                else:
                    files = [(url, fetch(url, want).decode()) for url, want in rest]
            lines.append(f'{name} {version}')
            lines.append(f'    License: {license}')
            lines.append('    In: ' + ('all' if len(on) == len(TARGETS) else ', '.join(sorted(on))))
            for path, text in files:
                text = '\n'.join(l.rstrip() for l in text.splitlines()).strip('\n')
                lines.append(f'    Text {numbers.setdefault(text, len(numbers) + 1)}: {path}')
            lines.append('')
    out = [f"""Notices for the libraries in build/

The libraries are Wasmtime {libraries.VERSION[1:]}'s, under the license in LICENSE. Below are the
{len(found)} Rust packages that Wasmtime's release build of them depends on, whether or
not each one left code in them. They also hold parts of Rust {RUST}'s standard
library, whose notices are in NOTICES-rust.html. Where a package offers a
choice of licenses, any of them may be used. Of those offered for ittapi and for
the zstd code inside zstd-sys, we use BSD-3-Clause.

"In" says which folders of build/ a package is for. The numbered texts follow
the list. Written by ci/notices.py.
""", *lines]
    for text, n in numbers.items():
        out += ['=' * 80, f'Text {n}', '=' * 80, '', text, '']
    archive = tarfile.open(fileobj=io.BytesIO(fetch(RUST_ARCHIVE, RUST_SHA256)))
    return {'NOTICES.txt': '\n'.join(out).encode(), 'NOTICES-rust.html': archive.extractfile(RUST_PAGE).read()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='compare the files with new ones')
    args = parser.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad = False
    for name, contents in make().items():
        path = os.path.join(root, name)
        if not args.check:
            with open(path, 'wb') as f:
                f.write(contents)
        elif not os.path.exists(path) or open(path, 'rb').read() != contents:
            print('differs:', name)
            bad = True
    if bad:
        sys.exit(1)
    print('NOTICES.txt and NOTICES-rust.html are', 'as made anew' if args.check else 'written')


if __name__ == '__main__':
    main()
