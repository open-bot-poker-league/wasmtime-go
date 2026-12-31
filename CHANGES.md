# What we changed

This is a copy of the Bytecode Alliance's
[wasmtime-go](https://github.com/bytecodealliance/wasmtime-go), taken at tag
`v48.0.0`, commit `c4fbe4aa2c4b79b6f00be80770ba7e95225a52e2`. It holds a newer
Wasmtime: the official libraries of
[48.0.12](https://github.com/bytecodealliance/wasmtime/releases/tag/v48.0.12) in
place of 48.0.0's. It isn't an official Bytecode Alliance release.

The code that calls Wasmtime is upstream's, unchanged. The C headers of the two
versions are the same but for the version number.

| File | Change |
|---|---|
| `build/*/libwasmtime.a`, `build/include/wasmtime.h` | Wasmtime 48.0.12's, from its release |
| `go.mod`, `includebuild.go`, `example_test.go`, `BUILD.bazel` | this copy's import path |
| `ci/libraries.py` | new, in place of `ci/download-wasmtime.py`: checks each archive's SHA-256 |
| `NOTICES.txt`, `NOTICES-rust.html`, `ci/notices.py` | new: the licenses of the Rust code inside the libraries, and the script that collects them |
| `README.md` | our own, in place of upstream's |
| `CHANGES.md` | new |
| `.github/`, `ci/test-vendoring.sh`, `ci/test-minimal-runtime/` | removed |

`python3 ci/libraries.py --check` fetches the official archives again and
compares `build/` with them. The archives' addresses and SHA-256 sums are in
that script.

The license is upstream's: Apache-2.0 with LLVM exceptions ([LICENSE](LICENSE)).
The libraries also hold other projects' Rust code, under its own licenses:
[NOTICES.txt](NOTICES.txt) and [NOTICES-rust.html](NOTICES-rust.html).
