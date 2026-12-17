from pathlib import Path
import shutil


__archinstall__version__ = 4.5
LIVE_ROOT = Path("/")
COMPONENTS = ("sway", "waybar", "xdg-desktop-portal", "fastfetch", "foot")
BRANDING_ASSETS = (
    "usr/share/pixmaps/slyux-transparan.png",
    "usr/share/backgrounds/slyux-wallpaper.jpg",
)


class Plugin:
    def on_install(self, installation):
        # Archinstall 4.5 calls this before useradd -m, which copies /etc/skel.
        target = Path(installation.target).resolve(strict=True)
        if target == Path("/") or not (target / "etc/arch-release").is_file():
            raise RuntimeError("Target instalasi Arch tidak valid; konfigurasi tidak disalin.")

        manifest = LIVE_ROOT / "usr/share/arch-sway/desktop-packages.txt"
        packages = [line.strip() for line in manifest.read_text().splitlines()
                    if line.strip() and not line.lstrip().startswith("#")]
        if not packages:
            raise RuntimeError("Daftar paket desktop kosong.")

        files = []
        os_release = LIVE_ROOT / "etc/os-release"
        os_release_destination = target / "etc/os-release"
        if (not os_release.is_file() or os_release.is_symlink()
                or not os_release_destination.resolve().is_relative_to(target)
                or os_release_destination.is_symlink()):
            raise RuntimeError(f"Identitas os-release tidak tersedia atau target tidak aman: {os_release}")
        files.append((os_release, os_release_destination))

        for component in COMPONENTS:
            source = LIVE_ROOT / "etc/skel/.config" / component
            if not source.is_dir() or source.is_symlink():
                raise RuntimeError(f"Konfigurasi desktop tidak tersedia: {source}")
            for path in source.rglob("*"):
                if path.is_symlink():
                    raise RuntimeError(f"Symlink konfigurasi tidak didukung: {path}")
                if path.is_file():
                    destination = target / "etc/skel/.config" / component / path.relative_to(source)
                    if not destination.resolve().is_relative_to(target) or destination.is_symlink():
                        raise RuntimeError(f"Path konfigurasi target tidak aman: {destination}")
                    files.append((path, destination))

        zshrc = LIVE_ROOT / "etc/skel/.zshrc"
        if not zshrc.is_file() or zshrc.is_symlink():
            raise RuntimeError(f"Konfigurasi Zsh tidak tersedia: {zshrc}")
        zsh_destination = target / "etc/skel/.zshrc"
        if not zsh_destination.resolve().is_relative_to(target) or zsh_destination.is_symlink():
            raise RuntimeError(f"Path konfigurasi target tidak aman: {zsh_destination}")
        files.append((zshrc, zsh_destination))

        for relative in BRANDING_ASSETS:
            source = LIVE_ROOT / relative
            destination = target / relative
            if not source.is_file() or source.is_symlink():
                raise RuntimeError(f"Aset branding tidak tersedia: {source}")
            if not destination.resolve().is_relative_to(target) or destination.is_symlink():
                raise RuntimeError(f"Path aset target tidak aman: {destination}")
            files.append((source, destination))

        installation.add_additional_packages(packages)
        useradd_defaults = target / "etc/default/useradd"
        if (not useradd_defaults.resolve().is_relative_to(target)
                or useradd_defaults.is_symlink()):
            raise RuntimeError(f"Konfigurasi useradd target tidak aman: {useradd_defaults}")
        useradd_defaults.parent.mkdir(parents=True, exist_ok=True)
        defaults = useradd_defaults.read_text() if useradd_defaults.exists() else ""
        lines = defaults.splitlines()
        if not any(line.startswith("SHELL=") for line in lines):
            lines.append("SHELL=/bin/zsh")
        useradd_defaults.write_text("\n".join(
            "SHELL=/bin/zsh" if line.startswith("SHELL=") else line for line in lines
        ) + "\n")
        for source, destination in files:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.relative_to(target).as_posix() == "etc/skel/.config/sway/config":
                # The installed system has no live welcome launcher.
                content = "".join(line for line in source.read_text().splitlines(keepends=True)
                                  if line.strip() != "exec arch-sway-welcome")
                destination.write_text(content)
            else:
                shutil.copyfile(source, destination)
            destination.chmod(0o644)
