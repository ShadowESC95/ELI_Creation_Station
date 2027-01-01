<!-- Adapted from ELI_Legal: packaging/release_notes.md @ 3b05ccd88f. Edited for ELI Creation Station; scripts/sync_reused.py --check says when the original changes. -->
ELI Creation Station: platform content, images, video, games and code, made on this machine, with ELI beside you on the project.

**@TAG@: the Mac apps open on the Macs they are for.** They were built for the build machine's own macOS 15, and an older Mac refused them. They are now built for macOS 14 on Apple silicon and macOS 13.5 on Intel, an older Mac is told so in plain words, and a release is published only once macOS has opened the finished download on both kinds of Mac.

**The main model runs on your graphics card.** On Windows and Linux it ran on the processor in every version before this one: the program asked itself to test the card with a command it did not have. NVIDIA, AMD, Intel and built-in graphics and both kinds of Mac are used now, each card first compared with the processor on your own computer. The first use takes up to half a minute longer for this, once. Tried on two NVIDIA cards; no AMD or Intel card has been tried yet.

**The Coding studio works on its own,** with no ELI v3 on the computer. On a Mac, ELI says so when macOS keeps the windows out of what it may see of the screen.

**ELI v3 knows what you made while it was closed.** It is told when both are next open, under the day you made it, and so are the projects from before ELI v3 was installed. Your library is brought up to date by itself. Settings → ELI turns it off.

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
