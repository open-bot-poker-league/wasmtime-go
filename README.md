# wasmtime-go for botpoker

This is the Open Bot Poker League's copy of
[wasmtime-go](https://github.com/bytecodealliance/wasmtime-go), the Go binding
of the WebAssembly runtime Wasmtime.
[`botpoker`](https://github.com/open-bot-poker-league/botpoker) runs bots in it.
We keep a copy so that `botpoker` can use a Wasmtime with security fixes that
upstream's binding hasn't released yet.

It isn't an official Bytecode Alliance release. The binding is upstream's 48.0.0
and the libraries are Wasmtime 48.0.12's. [CHANGES.md](CHANGES.md) lists what we
changed and how to check the libraries against the official ones.

You don't need to install this yourself: building `botpoker` fetches it. For any
other project, use
[upstream's wasmtime-go](https://github.com/bytecodealliance/wasmtime-go). Its
README also says how to use the package.

Found a security problem in our copy? Please
[report it privately](https://github.com/open-bot-poker-league/wasmtime-go/security/advisories/new), not in a public issue. Problems in
Wasmtime itself go to the [Bytecode Alliance](https://bytecodealliance.org/security).

The license is Apache-2.0 with LLVM exceptions ([LICENSE](LICENSE)). The
libraries also hold other projects' code, under its own licenses:
[NOTICES.txt](NOTICES.txt) and [NOTICES-rust.html](NOTICES-rust.html).
