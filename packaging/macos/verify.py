"""Check every bundled library, then start the disk image copy under Cocoa."""
import os
import subprocess
import sys
from pathlib import Path

from deploy import Dependency, links


class BundleCheck:
    def __init__(self, app: Path) -> None:
        self.contents = app / "Contents"
        self.binary = self.contents / "MacOS/QEdsac"

    def check(self) -> None:
        subprocess.run(["codesign", "--verify", "--deep", "--strict",
                        "--verbose=2", self.contents.parent], check=True)
        resources = self.contents / "Resources"
        for name in ("doc/EdsacTG.pdf", "doc/EdsacDoc.pdf", "doc/WWG1951.pdf",
                     "Edsac Tapes/Demonstration Programs/Hello.txt",
                     "Edsac Tapes/Demonstration Programs/Squares.txt",
                     "MacEdsac.icns", "qt.conf", "Licences/LICENSE"):
            if not (resources / name).stat().st_size:
                raise ValueError(f"Empty resource: {name}")
        for file in self.contents.rglob("*"):
            if file.is_symlink() and not file.resolve(strict=True).is_relative_to(
                    self.contents.resolve()):
                raise ValueError(f"External symbolic link: {file}")
        libraries = self.contents / "Frameworks"
        binaries = [self.binary, *libraries.glob("*.dylib"),
                    *[item / item.stem for item in libraries.glob("*.framework")],
                    *(self.contents / "PlugIns").rglob("*.dylib")]
        for binary in binaries:
            subprocess.run(["lipo", binary, "-verify_arch", "arm64"], check=True)
            for name in links(binary):
                if Dependency(name).system:
                    continue
                if not name.startswith(("@executable_path/../Frameworks/",
                                        "@executable_path/../PlugIns/")):
                    raise ValueError(f"Unresolved link in {binary}: {name}")
                library = self.binary.parent / name.split("/", 1)[1]
                if not library.is_file() or not library.resolve().is_relative_to(
                        self.contents.resolve()):
                    raise FileNotFoundError(library)
        print(f"Verified {len(binaries)} arm64 binaries and all library links.")

    def launch(self) -> None:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("QT_", "DYLD_", "QML"))}
        env.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", DYLD_PRINT_LIBRARIES="1")
        with subprocess.Popen([self.binary], cwd="/", env=env, stderr=subprocess.PIPE,
                              text=True) as app:
            try:
                log = app.communicate(timeout=5)[1]
                raise RuntimeError(f"App exited at launch: {app.returncode}\n{log}")
            except subprocess.TimeoutExpired:
                mapped = subprocess.run(
                    ["/usr/sbin/lsof", "-Fn", "-p", str(app.pid)],
                    capture_output=True, text=True, timeout=10, check=False)
                app.terminate()
                log = app.communicate(timeout=10)[1]
        for line in log.splitlines():
            if line.startswith("dyld[") and ("/opt/homebrew/" in line
                                             or "/usr/local/" in line):
                raise ValueError("External library loaded: " + line)
        if "/PlugIns/platforms/libqcocoa.dylib" not in log + mapped.stdout:
            raise RuntimeError(f"Could not confirm Cocoa start-up.\n{log[-1600:]}")
        print("QEdsac launched with bundled Cocoa plug-in and no Homebrew libraries.")


if __name__ == "__main__":
    check = BundleCheck(Path(sys.argv[1]).resolve())
    check.check()
    check.launch()
