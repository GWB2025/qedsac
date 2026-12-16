# QEdsac for Apple silicon

This personal, non-commercial build of QEdsac 1.0 targets Apple silicon Macs, including the M1 Mac mini. The build machine sets the minimum macOS version. A Sequoia build targets macOS 15 or later, while a Tahoe build requires macOS 26 or later. It includes Qt 5, the original tapes, the subroutine library and all three PDF manuals. You do not need to install Homebrew, Qt or the Xcode tools to run it.

## Installation

1. Download the disk image and its SHA-256 checksum. For an Actions download, first double-click the ZIP in Finder to extract both files.
2. In Terminal, type `shasum -a 256 ` with a trailing space. Drag the DMG from Finder into Terminal, press Return and compare the result with the checksum. Stop if they differ.
3. Open the DMG. Drag **QEdsac** to **Applications**, then eject the disk.
4. Open **QEdsac** from Applications. The splash screen gives way to the menu and simulator windows.

The app has an ad hoc signature. It has no Apple Developer ID signature or Apple notarisation. If macOS cannot verify the developer, and you trust this build, try opening the app once and follow [Apple’s instructions](https://support.apple.com/en-gb/guide/mac-help/mh40616/mac) for **System Settings → Privacy & Security → Open Anyway**. This applies to QEdsac alone. Stop if macOS reports malware or a damaged file.

## First run

Choose **File → Open**. The first time, the file chooser starts in **Edsac Tapes**. If it opens elsewhere, the tape library is in the sidebar. Select **Demonstration Programs**.

| Tape | Initial Orders | What to do |
| --- | --- | --- |
| Hello.txt | 2 | Press **Start**. Wait for the stop light, then press **Reset**. The teleprinter should print `HI`. |
| Squares.txt | 1 | Press **Clear** and then **Start** to run the squares demonstration. |

Keep the program you want to run as the most recently active editor window. The originals are read-only. Choose **File → Save As** for an editable copy. A good place for your own programs is **Documents/EDSAC/Tapes** in a folder covered by Time Machine or another backup. The **Help** menu opens the manuals offline.

To uninstall, quit and move QEdsac from Applications to the Bin. This leaves your own tapes alone.

## Rebuilding

The standard [Actions workflow](https://github.com/GWB2025/qedsac/actions/workflows/macos.yml) builds when relevant files change on main. Choose **Run workflow** on that page to pick macOS 15 or 26. Push builds use GitHub’s current Apple silicon image. The run summary shows the exact operating system version and the disk image checksum. A successful run attaches a ZIP containing the DMG and its checksum.

For a local build, use an arm64 shell on macOS 15 or 26 with Xcode command line tools, Homebrew, CMake and Python 3.10 or later. From a checkout of this fork run the following commands.

```sh
brew install qt@5
bash packaging/macos/build.sh
```

The resulting image and checksum are in `dist/`. The build uses the Homebrew Qt 5 frameworks dynamically. The Mac packaging sets the simulator's existing data and documentation directories at compile time. They follow the executable when the app moves. The separate test executable runs the original Hello tape using the same objects as the app. It is removed before signing. The last checks validate the disk image, mount it read-only, inspect the app signature, arm64 architecture and library paths, and launch the actual application.

## Credits and terms

Martin Campbell-Kelly wrote the original simulator. Lee Wittenberg adapted it to Qt and C++. The [upstream licence](LICENSE) covers unmodified non-commercial use. The separate files in `packaging/macos` and `.github/workflows` provide this distribution. The original simulator sources, tapes and documentation are unchanged from [upstream 1.0](https://github.com/qedsac/qedsac/tree/24900789e4bfd950ae293e6692f9142ef5b3cc0e).

Qt 5 is dynamically linked under the GNU LGPL version 3. See the Licences folder on the disk for the text, third-party notices and exact Homebrew build recipes. The recipes include source archive URLs, checksums and patch information. To use a different compatible build of Qt, rebuild with that Qt 5 installation in place of the Homebrew prefix in the packaging script.
