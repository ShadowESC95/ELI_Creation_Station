<!-- Adapted from ELI_Legal: packaging/release_notes.md @ 3b05ccd88f. Edited for ELI Creation Station; scripts/sync_reused.py --check says when the original changes. -->
ELI Creation Station: platform content, images, video, games and code, made on this machine, with ELI beside you on the project.

**@TAG@: Images gains ELI v3's Image Studio choices.** The kind of picture (landscape, poster, emblem, product, city, space…), its colours (Violet dusk, Neon noir, Golden storm…) and, with an image model, its quality: Draft is quicker, Best finer, a share of the model's own steps. An image model now draws the style, kind and colours you choose, and one job's steps are no longer every later job's. The style cards wrap instead of widening the page past the window. Python 3.14 is tested, and the installers from the source on 3.12 and 3.14 on every system, an Intel Mac included, where the installer now compiles cryptography with Rust and OpenSSL from Homebrew. Security reports go to Creation Station's own advisories.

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
