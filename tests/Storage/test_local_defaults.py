"""Native staged-filesystem checks; never invoke host jail creation or system services."""
import grp
import os
from pathlib import Path
import pwd
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = ROOT / "freebsd/integrated/05-local-storage.sh"

class LocalDefaults(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="azuracast-local-defaults-")
        self.addCleanup(self.temporary.cleanup)
        self.dest = Path(self.temporary.name)
        owner = pwd.getpwuid(os.getuid()).pw_name
        group = grp.getgrgid(os.getgid()).gr_name
        self.env = dict(os.environ, DESTDIR=str(self.dest), APP_OWNER=owner, APP_GROUP=group,
                        PG_OWNER=owner, PG_GROUP=group)

    def layout(self):
        subprocess.run(["sh", str(LAYOUT)], env=self.env, check=True, capture_output=True)

    def test_local_directories_and_permissions(self):
        self.layout()
        for path, mode in [("var/azuracast/stations", 0o750), ("var/azuracast/storage/uploads", 0o750),
                           ("var/azuracast/www_tmp", 0o770), ("var/azuracast/www_tmp/sftpgo_temp", 0o770),
                           ("var/db/postgres", 0o700)]:
            target = self.dest / path
            self.assertTrue(target.is_dir(), path)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), mode, path)
            self.assertEqual(target.stat().st_uid, os.getuid(), path)

    def test_repeat_preserves_existing_state(self):
        self.layout()
        marker = self.dest / "var/db/postgres/existing-data"
        marker.write_text("preserve")
        self.layout()
        self.assertEqual(marker.read_text(), "preserve")

    def test_existing_postgresql_directory_is_not_reowned_or_chmodded(self):
        target = self.dest / "var/db/postgres"
        target.mkdir(parents=True, mode=0o750)
        self.layout()
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o750)

    def test_relative_staging_destination_is_rejected(self):
        self.env["DESTDIR"] = "relative"
        result = subprocess.run(["sh", str(LAYOUT)], env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)

    def test_database_configuration_defaults_to_local_and_preserves_other_keys(self):
        app = self.dest / "www"
        app.mkdir()
        vendor = Path(os.environ.get("AZURACAST_TEST_VENDOR", str(ROOT / "vendor")))
        if not (vendor / "autoload.php").exists():
            self.skipTest("Install Composer dependencies or set AZURACAST_TEST_VENDOR")
        (app / "vendor").symlink_to(vendor, target_is_directory=True)
        config = app / "azuracast.env"
        config.write_text("UNRELATED_SETTING=preserved\n")
        env = dict(os.environ, AZURACAST_PATH=str(app))
        for _ in range(2):
            result = subprocess.run(["sh", str(ROOT / "freebsd/webapp/configure-db.sh")],
                                    env=env, input="\n\nDisposableTestPassword123\n", text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        values = {k:v.strip('"') for k,v in (line.split("=",1) for line in config.read_text().splitlines() if line and not line.startswith("#"))}
        self.assertEqual(values["POSTGRES_HOST"], "127.0.0.1")
        self.assertEqual(values["POSTGRES_PORT"], "5432")
        self.assertEqual(values["UNRELATED_SETTING"], "preserved")
        self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o600)
        self.assertNotIn("DisposableTestPassword123", result.stdout)

if __name__ == "__main__":
    unittest.main(verbosity=2)
