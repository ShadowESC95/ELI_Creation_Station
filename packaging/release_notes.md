<!-- Adapted from ELI_Legal: packaging/release_notes.md @ 3b05ccd88f. Edited for ELI Creation Station; scripts/sync_reused.py --check says when the original changes. -->
ELI Creation Station: platform content, images, video, games and code, made on this machine, with ELI beside you on the project.

**@TAG@: ELI answers in its panel, knows who it is talking to, and uses the graphics card on any machine.** The ELI panel takes clicks again (the notes that rise in the corner had lain over it), and toasts now sit beside it. With ELI v3 running, the panel is ELI's own conversation: ELI answers as itself, with what it knows of you, and follows what was said; a request to make something still comes with its cards. When ELI v3 runs on the same machine, Creation Station tells it what you make and keeps your brand kits there, so ELI knows them wherever you talk to it (Settings → ELI turns it off; ELI v3 can forget any of it). The installers now carry the Vulkan graphics pack, so GGUF models use the graphics card from any maker, not the processor only. On Intel Macs, cryptography is the current version (built with its own OpenSSL inside), which fixes known vulnerabilities in the one that shipped before. Every package is held at an exact version (requirements.lock.txt), so a new upstream release cannot change a build; and every copy, a source checkout included, needs a licence or its seven-day trial.

## Which file

| Your system | Download |
|---|---|
| Linux, nothing to install | `ELI_Creation_Station-…-linux-x86_64.AppImage`: `chmod +x` it and run it |
| Linux, installed for your user | `ELI_Creation_Station-…-linux-x86_64.run`: `sh <file>` (and `--uninstall` to remove) |
| Debian, Ubuntu | `eli-creation_…_amd64.deb`: `sudo apt install ./<file>` |
| Windows 10 or 11, 64-bit | `ELI_Creation_Station-…-windows-x64-setup.exe` |
| macOS, Apple silicon | `ELI_Creation_Station-…-macos-arm64.dmg` |
| macOS, Intel | `ELI_Creation_Station-…-macos-x86_64.dmg` |

## Before you run it

- **These builds are not signed.** Windows SmartScreen and macOS Gatekeeper will warn. Check your download against `SHA256SUMS` first: `sha256sum -c SHA256SUMS --ignore-missing`.
- **An installed copy runs a seven-day trial from its first use**, then needs a licence key: an ELI Creation Station key, or an ELI v3 key that includes it. The terms are in `LICENSE`, shipped with every build.
- No model ships inside: choose a main model (a GGUF file, or a model server on this machine) in Settings, or open Creation Station from ELI v3 to use ELI v3's.
