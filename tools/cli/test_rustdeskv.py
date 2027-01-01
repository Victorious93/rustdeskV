"""Tests for the rustdeskv command line. The RustDeskV program and Android are simulated; no device is involved."""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

import rustdeskv as cli

KEY = "A" * 43 + "="
OTHER_KEY = "B" * 43 + "="


class FakeRustDesk:
    """Stands in for `rustdesk <args>` on a PC: options, ID and version."""

    def __init__(self, ident="111222333", ver="1.5.3", keeps=True):
        self.options, self.ident, self.ver, self.keeps = {}, ident, ver, keeps

    def __call__(self, *args, stdin=None):
        if args[0] == "--version":
            return self.ver
        if args[0] == "--get-id":
            return self.ident
        if args[0] == "--option" and len(args) == 2:
            return self.options.get(args[1], "")
        if args[0] == "--option":
            if self.keeps:
                self.options[args[1]] = args[2]
            return ""
        raise AssertionError(args)


class Case(unittest.TestCase):
    phone = False
    root = True

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fake = FakeRustDesk()
        self.state_file = os.path.join(tmp.name, "state.json")
        env = {"RUSTDESKV_STATE": self.state_file, "PREFIX": "/data/data/com.termux/files/usr" if self.phone else ""}
        for patch in (mock.patch.dict(os.environ, env),
                      mock.patch.object(cli, "rustdesk", self.fake),
                      mock.patch.object(cli, "is_root", lambda: self.root),
                      mock.patch.object(cli.shutil, "which",
                                        lambda n: "/usr/bin/rustdesk" if n == "rustdesk" and not self.phone else None),
                      mock.patch.object(cli.sys.stdin, "isatty", lambda: True)):
            patch.start()
            self.addCleanup(patch.stop)

    def cli(self, *args, answer="y"):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch("builtins.input", lambda _: answer):
            code = cli.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def code(self, name="pixel", ident="444555666", server="10.0.0.5", key=KEY):
        return cli.make_code(name, ident, server, server, key)


class PairingOnComputer(Case):
    def test_pair_limits_the_computer_to_that_id(self):
        status, _ = self.cli("pair", self.code())
        self.assertEqual(status, 0)
        self.assertEqual(self.fake.options["id-whitelist"], "444555666")
        self.assertIn("pixel", self.cli("list")[1])

    def test_answering_no_changes_nothing(self):
        status, _ = self.cli("pair", self.code(), answer="n")
        self.assertEqual(status, 1)
        self.assertEqual(self.fake.options, {})
        self.assertFalse(os.path.exists(self.state_file))

    def test_pairing_needs_a_person_at_a_terminal(self):
        with mock.patch.object(cli.sys.stdin, "isatty", lambda: False):
            status, text = self.cli("pair", self.code())
        self.assertEqual(status, 1)
        self.assertIn("confirmed by you", text)
        self.assertEqual(self.fake.options, {})

    def test_ids_added_by_hand_are_kept(self):
        self.fake.options["id-whitelist"] = "999888777"
        self.cli("pair", self.code())
        self.cli("unpair", "pixel")
        self.assertEqual(self.fake.options["id-whitelist"], "999888777")

    def test_removing_the_last_device_does_not_open_the_computer(self):
        self.cli("pair", self.code())
        status, _ = self.cli("unpair", "pixel")
        self.assertEqual(status, 0)
        left = self.fake.options["id-whitelist"]
        self.assertTrue(left.startswith(cli.NONE_PAIRED), left)
        self.assertEqual(self.cli("list")[1].strip(), "No paired devices.")

    def test_lock_off_opens_it_again(self):
        self.cli("pair", self.code())
        self.assertEqual(self.cli("lock", "off")[0], 0)
        self.assertEqual(self.fake.options["id-whitelist"], "")

    def test_a_setting_that_does_not_stick_is_reported_and_not_saved(self):
        self.fake.keeps = False
        status, text = self.cli("pair", self.code())
        self.assertEqual(status, 1)
        self.assertIn("did not keep", text)
        self.assertFalse(os.path.exists(self.state_file))

    def test_old_rustdesk_is_not_claimed_to_be_locked(self):
        self.fake.ver = "1.4.0"
        status, text = self.cli("pair", self.code())
        self.assertEqual(status, 1)
        self.assertIn("too old", text)

    def test_another_server_is_refused(self):
        self.fake.options.update({"custom-rendezvous-server": "10.0.0.9", "key": KEY})
        status, text = self.cli("pair", self.code())
        self.assertEqual(status, 1)
        self.assertIn("another server", text)

    def test_default_port_is_the_same_server(self):
        self.fake.options.update({"custom-rendezvous-server": "10.0.0.5:21116", "key": KEY})
        self.assertEqual(self.cli("pair", self.code())[0], 0)

    def test_server_set_writes_own_server_only(self):
        self.assertEqual(self.cli("server", "set", "10.0.0.5", KEY)[0], 0)
        self.assertEqual(self.fake.options["custom-rendezvous-server"], "10.0.0.5")
        self.assertEqual(self.fake.options["relay-server"], "10.0.0.5")
        status, text = self.cli("server", "set", "rs-ny.rustdesk.com", KEY)
        self.assertEqual(status, 1)
        self.assertIn("public servers", text)


class PairingWithoutAdmin(Case):
    root = False

    def test_saved_but_says_the_computer_is_not_locked(self):
        status, text = self.cli("pair", self.code())
        self.assertEqual(status, 0)
        self.assertIn("sudo rustdeskv pair", text)
        self.assertEqual(self.fake.options, {})

    def test_cannot_pretend_to_remove_access(self):
        self.cli("pair", self.code())
        status, text = self.cli("unpair", "pixel")
        self.assertEqual(status, 1)
        self.assertIn("sudo", text)
        self.assertIn("pixel", self.cli("list")[1])


class Phone(Case):
    phone = True
    root = False

    def test_code_from_phone_carries_recorded_id_and_server(self):
        self.cli("id", "set", "444 555 666")
        self.cli("server", "set", "10.0.0.5", KEY)
        status, text = self.cli("code", "--name", "pixel")
        self.assertEqual(status, 0)
        self.assertEqual(cli.read_code(text.strip()),
                         {"name": "pixel", "id": "444555666", "server": "10.0.0.5", "relay": "10.0.0.5",
                          "key": KEY})

    def test_pair_says_what_the_app_still_needs(self):
        status, text = self.cli("pair", self.code(name="pc", ident="111222333"))
        self.assertEqual(status, 0)
        self.assertIn("Settings > ID whitelisting", text)

    def test_connect_opens_the_app_without_a_password(self):
        self.cli("pair", self.code(name="pc", ident="MyPc_home"))
        done = subprocess.CompletedProcess([], 0, "Starting: Intent", "")
        with mock.patch.object(cli, "run", return_value=done) as run:
            self.assertEqual(self.cli("connect", "pc", "--terminal")[0], 0)
        argv = run.call_args[0][0]
        self.assertEqual(argv[argv.index("-d") + 1], "rustdesk://terminal/MyPc_home")
        self.assertEqual(argv[argv.index("-p") + 1], "com.victorious.rustdeskv")

    def test_a_mistyped_name_is_not_used_as_an_id(self):
        with mock.patch.object(cli, "run") as run:
            status, text = self.cli("connect", "offcie")
        self.assertEqual(status, 1)
        self.assertIn("no such paired device", text)
        run.assert_not_called()

    def test_host_cannot_be_started_from_termux(self):
        status, text = self.cli("host", "on")
        self.assertEqual(status, 1)
        self.assertIn("in the RustDeskV app", text)


class Codes(unittest.TestCase):
    def test_hostile_codes_are_refused(self):
        bad = [cli.make_code("x", "*", "", "", ""),                       # would allow every ID
               cli.make_code("x", "--password", "", "", ""),
               cli.make_code("x y", "444555666", "", "", ""),
               cli.make_code("x", "444555666", "a b", "a", KEY),
               cli.make_code("x", "444555666", "rustdesk.com", "rustdesk.com", KEY),
               "RDV1.!!!", "hello"]
        for code in bad:
            with self.subTest(code=code), self.assertRaises(cli.Failure):
                cli.read_code(code)

    def test_code_holds_no_password_field(self):
        import base64
        body = cli.make_code("x", "444555666", "10.0.0.5", "10.0.0.5", OTHER_KEY)[len(cli.PREFIX):]
        self.assertNotIn(b"password", base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))


if __name__ == "__main__":
    unittest.main()
