from pathlib import Path
import shutil


__archinstall__version__ = 4.5
LIVE_ROOT = Path("/")
COMPONENTS = ("sway", "waybar", "xdg-desktop-portal", "fastfetch")
BRANDING_ASSETS = ("usr/share/pixmaps/slyux-transparan.png",)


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

        for relative in BRANDING_ASSETS:
            source = LIVE_ROOT / relative
            destination = target / relative
            if not source.is_file() or source.is_symlink():
                raise RuntimeError(f"Aset branding tidak tersedia: {source}")
            if not destination.resolve().is_relative_to(target) or destination.is_symlink():
                raise RuntimeError(f"Path aset target tidak aman: {destination}")
            files.append((source, destination))

        installation.add_additional_packages(packages)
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
