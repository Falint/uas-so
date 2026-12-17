import importlib.util
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "installer_plugin", ROOT / "airootfs/usr/share/arch-sway/installer-plugin.py"
)
plugin = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(plugin)


class InstallerPluginTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.live = self.root / "live"
        for relative in ("etc/skel", "usr/share/arch-sway"):
            shutil.copytree(ROOT / "airootfs" / relative, self.live / relative)
        (self.live / "etc").mkdir(exist_ok=True)
        shutil.copyfile(ROOT / "airootfs/etc/os-release", self.live / "etc/os-release")
        backgrounds = self.live / "usr/share/backgrounds"
        backgrounds.mkdir(parents=True)
        shutil.copyfile(ROOT / "airootfs/usr/share/backgrounds/slyux-wallpaper.jpg",
                        backgrounds / "slyux-wallpaper.jpg")
        pixmaps = self.live / "usr/share/pixmaps"
        pixmaps.mkdir(parents=True)
        shutil.copyfile(ROOT / "airootfs/usr/share/pixmaps/slyux-transparan.png",
                        pixmaps / "slyux-transparan.png")
        self.target = self.root / "target"
        (self.target / "etc").mkdir(parents=True)
        (self.target / "etc/arch-release").touch()
        self.installation = SimpleNamespace(target=self.target, add_additional_packages=Mock())
        self.patch = patch.object(plugin, "LIVE_ROOT", self.live)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_installs_manifest_and_seeds_only_desktop_defaults(self):
        plugin.Plugin().on_install(self.installation)
        expected = (self.live / "usr/share/arch-sway/desktop-packages.txt").read_text().split()
        self.installation.add_additional_packages.assert_called_once_with(expected)
        for component in plugin.COMPONENTS:
            for source in (self.live / "etc/skel/.config" / component).rglob("*"):
                if not source.is_file():
                    continue
                target = self.target / source.relative_to(self.live)
                expected_content = source.read_text().replace("exec arch-sway-welcome\n", "")
                self.assertEqual(target.read_text(), expected_content)
                self.assertEqual(target.stat().st_mode & 0o777, 0o644)
        self.assertFalse((self.target / "etc/sudoers.d").exists())
        self.assertFalse((self.target / "etc/passwd").exists())
        self.assertFalse((self.target / "etc/systemd/system/getty@tty1.service.d").exists())
        self.assertIn("exec arch-sway-welcome", (self.live / "etc/skel/.config/sway/config").read_text())

    def test_installs_wallpaper(self):
        plugin.Plugin().on_install(self.installation)
        self.assertEqual(
            (self.target / "usr/share/backgrounds/slyux-wallpaper.jpg").read_bytes(),
            (self.live / "usr/share/backgrounds/slyux-wallpaper.jpg").read_bytes(),
        )

    def test_installs_os_release_identity(self):
        plugin.Plugin().on_install(self.installation)
        installed = self.target / "etc/os-release"
        self.assertEqual(installed.read_text(), (self.live / "etc/os-release").read_text())
        self.assertEqual(installed.stat().st_mode & 0o777, 0o644)

    def test_user_home_skeleton_is_ready_before_account_creation(self):
        plugin.Plugin().on_install(self.installation)
        # Mirror useradd -m's skeleton copy for arbitrary account names.
        for name in ("alice", "budi"):
            home = self.target / "home" / name
            shutil.copytree(self.target / "etc/skel", home)
            self.assertTrue((home / ".config/waybar/config.jsonc").is_file())
            self.assertTrue((home / ".config/waybar/style.css").is_file())
            self.assertNotIn("arch-sway-welcome", (home / ".config/sway/config").read_text())

    def test_host_root_and_invalid_target_are_rejected(self):
        for target in (Path("/"), self.root):
            self.installation.target = target
            with self.subTest(target=target), self.assertRaises(RuntimeError):
                plugin.Plugin().on_install(self.installation)
        self.installation.add_additional_packages.assert_not_called()

    def test_missing_source_fails_before_installing_packages(self):
        shutil.rmtree(self.live / "etc/skel/.config/sway")
        with self.assertRaises(RuntimeError):
            plugin.Plugin().on_install(self.installation)
        self.installation.add_additional_packages.assert_not_called()

    def test_target_symlink_cannot_write_outside_target(self):
        (self.target / "etc/skel").symlink_to(self.live / "etc/skel")
        with self.assertRaises(RuntimeError):
            plugin.Plugin().on_install(self.installation)
        self.installation.add_additional_packages.assert_not_called()

    def test_package_failure_prevents_config_copy(self):
        self.installation.add_additional_packages.side_effect = RuntimeError("package failure")
        with self.assertRaisesRegex(RuntimeError, "package failure"):
            plugin.Plugin().on_install(self.installation)
        self.assertFalse((self.target / "etc/skel").exists())


if __name__ == "__main__":
    unittest.main()
