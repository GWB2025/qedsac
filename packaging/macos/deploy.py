"""Bundle only QEdsac's Qt plug-ins and their non-system Mach-O dependencies."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


def read_links(output: str) -> list[str]:
    return [line.strip().split(" (compatibility version", 1)[0]
            for line in output.splitlines() if line.startswith("\t")]


def plugin_identity(group: str, items: list[str]) -> str:
    # Qt plug-ins may be dylibs with an LC_ID_DYLIB or plain Mach-O bundles.
    if items and Path(items[0]).name == Path(group).name:
        return "@executable_path/../PlugIns/" + group
    return ""


def links(path: Path) -> list[str]:
    output = subprocess.check_output(["otool", "-arch", "arm64", "-L", path],
                                     text=True)
    return read_links(output)


@dataclass(frozen=True)
class Dependency:
    name: str

    @property
    def system(self) -> bool:
        return self.name.startswith(("/System/Library/", "/usr/lib/"))

    @property
    def relative(self) -> Path:
        path = Path(self.name)
        if ".." in path.parts:
            raise ValueError(self.name)
        for index, part in enumerate(path.parts):
            if part.endswith(".framework"):
                return Path(*path.parts[index:])
        return Path(path.name)

    @property
    def install_name(self) -> str:
        return "@executable_path/../Frameworks/" + str(self.relative)


class Bundler:
    def __init__(self, app: Path, qt: Path, brew: Path) -> None:
        self.contents = app / "Contents"
        self.qt = qt
        self.brew = brew
        self.frameworks = self.contents / "Frameworks"
        self.copied: dict[Path, Path] = {}

    def source(self, dep: Dependency, owner: Path) -> Path:
        if dep.name.startswith("@loader_path/"):
            return (owner.parent / dep.name[len("@loader_path/"):]).resolve(strict=True)
        if dep.name.startswith("@rpath/"):
            for root in (self.qt / "lib", self.brew / "lib", owner.parent):
                candidate = root / dep.relative
                if candidate.is_file():
                    return candidate.resolve()
        if not dep.name.startswith("/"):
            raise ValueError(f"Unknown install name in {owner}: {dep.name}")
        return Path(dep.name).resolve(strict=True)

    def library(self, dep: Dependency, owner: Path) -> None:
        src = self.source(dep, owner)
        dest = self.frameworks / dep.relative
        if dest in self.copied:
            if src != self.copied[dest]:
                raise ValueError(f"Conflicting sources for {dest}")
            return
        self.copied[dest] = src
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        if ".framework/" in str(dest):
            # Copy a standard versioned framework without headers or build files.
            root = dest.parents[2]
            resources = src.parent / "Resources"
            if resources.is_dir():
                shutil.copytree(resources, dest.parent / "Resources", symlinks=True)
                (root / "Resources").symlink_to("Versions/Current/Resources")
            (root / "Versions/Current").symlink_to(dest.parent.name)
            (root / dest.name).symlink_to("Versions/Current/" + dest.name)
        self.relocate(dest, src, dep.install_name)

    def relocate(self, dest: Path, src: Path, identity: str = "") -> None:
        print("Preparing", dest.relative_to(self.contents), flush=True)
        dest.chmod(0o755)
        changes = ["-id", identity] if identity else []
        items = links(dest)
        if identity:  # first entry of a dylib is its own install name
            items = items[1:]
        for item in items:
            dep = Dependency(item)
            if dep.system:
                continue
            self.library(dep, src)
            changes.extend(["-change", item, dep.install_name])
        commands = subprocess.check_output(["otool", "-l", dest], text=True)
        for path in set(re.findall(r"cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) "
                                   r"\(offset \d+\)", commands)):
            if path.startswith(("/opt/", "/usr/local/", "/Users/")):
                changes.extend(["-delete_rpath", path])
        if changes:
            subprocess.run(["install_name_tool", *changes, dest], check=True)
        subprocess.run(["codesign", "--force", "--sign", "-", dest], check=True)

    def deploy(self) -> None:
        for group in ("platforms/libqcocoa.dylib", "styles/libqmacstyle.dylib",
                      "audio/libqtaudio_coreaudio.dylib",
                      "printsupport/libcocoaprintersupport.dylib"):
            src = self.qt / "plugins" / group
            dest = self.contents / "PlugIns" / group
            if not src.exists():
                available = list(src.parent.glob("*.dylib"))
                raise FileNotFoundError(f"{src} absent, found {available}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            self.relocate(dest, src, plugin_identity(group, links(src)))
        for exe in (self.contents / "MacOS").iterdir():
            self.relocate(exe, exe)
        (self.contents / "Resources/qt.conf").write_text(
            "[Paths]\nPlugins = PlugIns\n", encoding="utf-8")
        for item in self.frameworks.glob("*.framework"):
            subprocess.run(["codesign", "--force", "--sign", "-", item], check=True)


if __name__ == "__main__":
    Bundler(*(Path(arg).resolve() for arg in sys.argv[1:])).deploy()
