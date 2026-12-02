import json
import os
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "airootfs/usr/local/bin/arch-sway-welcome"
PRESET = ROOT / "airootfs/usr/share/arch-sway/archinstall.json"

# Stub the live environment and GUI. No real installer or privileged command runs.
HARNESS = r'''
id() { printf '%s\n' "$TEST_USER"; }
function [ {
    if [[ "$*" == '! -d /run/archiso/bootmnt ]' ]]; then
        (( TEST_LIVE == 0 )); return
    fi
    if [[ "$*" == '! -r /usr/share/arch-sway/archinstall.json ]' ]]; then
        (( TEST_PRESET == 0 )); return
    fi
    if [[ "$*" == '! -r /usr/share/arch-sway/installer-plugin.py ]' ]]; then
        (( TEST_PLUGIN == 0 )); return
    fi
    builtin [ "$@"
}
zenity() {
    printf 'zenity:%s\n' "$1"
    if [[ "$1" == --question ]]; then return "$TEST_CHOICE"; fi
}
exec() { printf 'exec:%s\n' "$@"; }
source "$1"
'''


class LiveWelcomeTest(unittest.TestCase):
    def run_launcher(self, *, user="live", live="1", preset="1", plugin="1", choice="0"):
        return subprocess.run(
            ["bash", "-c", HARNESS, "test", str(LAUNCHER)],
            env={**os.environ, "TEST_USER": user, "TEST_LIVE": live,
                 "TEST_PRESET": preset, "TEST_PLUGIN": plugin, "TEST_CHOICE": choice},
            text=True, capture_output=True,
        )

    def test_try_live_and_close_never_start_installer(self):
        result = self.run_launcher(choice="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "zenity:--question\n")

    def test_install_opens_terminal_with_interactive_preset(self):
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "zenity:--question", "exec:foot", "exec:--title=Installer UAS-SO",
            "exec:--hold", "exec:sudo", "exec:archinstall", "exec:--config",
            "exec:/usr/share/arch-sway/archinstall.json",
            "exec:--plugin", "exec:/usr/share/arch-sway/installer-plugin.py",
        ])

    def test_missing_preset_shows_error_without_installing(self):
        result = self.run_launcher(preset="0")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "zenity:--question\nzenity:--error\n")

    def test_dialog_failure_is_not_treated_as_install(self):
        result = self.run_launcher(choice="5")
        self.assertEqual(result.returncode, 5)
        self.assertNotIn("exec:", result.stdout)

    def test_missing_plugin_blocks_installer(self):
        result = self.run_launcher(plugin="0")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "zenity:--question\nzenity:--error\n")

    def test_only_live_user_on_live_boot_sees_dialog(self):
        for kwargs in ({"user": "root"}, {"user": "owner"}, {"live": "0"}):
            with self.subTest(**kwargs):
                result = self.run_launcher(**kwargs)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_public_preset_leaves_disk_and_credentials_to_user(self):
        preset = json.loads(PRESET.read_text())
        for key in ("disk_config", "disk_encryption", "users", "root_enc_password"):
            self.assertNotIn(key, preset)
        self.assertEqual(preset["custom_commands"], [])


if __name__ == "__main__":
    unittest.main()
