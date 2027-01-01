<!-- Adapted from ELI_Legal: packaging/release_notes.md @ 3b05ccd88f. Edited for ELI Creation Station; scripts/sync_reused.py --check says when the original changes. -->
ELI Creation Station: platform content, images, video, games and code, made on this machine, with ELI beside you on the project.

**@TAG@: ask ELI v3, and Creation Station does the work.** "Compose a calm tune in Creation Station", "write posts for X and LinkedIn about our spring sale", "make a browser game about catching stars": ELI starts it, tells you how it goes, and where the result is. Pictures, posts, music, sounds, video adverts and games. ELI v3 3.0.205 or newer is needed for that. The same work runs from a terminal without ELI: `eli-creation work FILE`. Creation Station also works with ELI v4 when it comes. It needs no ELI: without one, nothing changes.

## Which file

| Your system | Download |
|---|---|
| Linux, nothing to install | `ELI_Creation_Station-…-linux-x86_64.AppImage`: `chmod +x` it and run it |
| Linux, installed for your user | `ELI_Creation_Station-…-linux-x86_64.run`: `sh <file>` (and `--uninstall` to remove) |
| Debian, Ubuntu | `eli-creation_…_amd64.deb`: `sudo apt install ./<file>` |
| Windows 10 or 11, 64-bit | `ELI_Creation_Station-…-windows-x64-setup.exe` |
| macOS 14 or newer, Apple silicon (M1 and later) | `ELI_Creation_Station-…-macos-arm64.dmg` |
| macOS 13.5 or newer, Intel | `ELI_Creation_Station-…-macos-x86_64.dmg` |

## Before you run it

- **These builds are not signed.** Windows SmartScreen and macOS Gatekeeper will warn. On a Mac: open it, click **Done**, then System Settings → Privacy & Security → **Open Anyway**, once. Check your download against `SHA256SUMS` first: `sha256sum -c SHA256SUMS --ignore-missing`.
- **An installed copy runs a seven-day trial from its first use**, then needs a licence key: an ELI Creation Station key, or an ELI v3 key that includes it. The terms are in `LICENSE`, shipped with every build.
- No model ships inside: choose a main model (a GGUF file, or a model server on this machine) in Settings, or open Creation Station from ELI v3 to use ELI v3's.
