"""Costume slots for online play (launcher/costume_slots.py, docs/PLAN_NEXT.md "Costume slots (online only)").

Only copies of the system save are moved; nothing is deleted. A slot is used by online games only; offline the
game keeps its one save. The customization bytes here are fake (zeros with a marker), never game data.
"""
import json
import os
import sys
import tempfile
import unittest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
import costume_slots as cs  # noqa: E402
import core  # noqa: E402


def fake_save(tag):
    return bytes([tag]) * cs.SAVE_SIZE


class SlotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        self.offline = os.path.join(self.out, "offline", "SYS-DATA")
        os.makedirs(os.path.dirname(self.offline))
        with open(self.offline, "wb") as f:
            f.write(fake_save(1))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, data):
        with open(path, "wb") as f:
            f.write(data)

    def test_save_to_slot_copies_the_offline_save_and_keeps_it(self):
        path = cs.save_to_slot(self.out, 2, self.offline)
        self.assertEqual(path, cs.slot_file(self.out, 2))
        self.assertTrue(cs.valid_copy(path))
        with open(path, "rb") as f, open(self.offline, "rb") as g:
            self.assertEqual(f.read(), g.read())

    def test_wrong_size_or_missing_source_is_refused_with_a_sentence(self):
        self.write(self.offline, b"short")
        with self.assertRaises(cs.SlotError):
            cs.save_to_slot(self.out, 1, self.offline)
        with self.assertRaises(cs.SlotError):
            cs.save_to_slot(self.out, 1, os.path.join(self.out, "nothing"))
        self.assertFalse(os.path.exists(cs.slot_file(self.out, 1)))

    def test_slot_numbers_are_checked(self):
        for bad in (0, 4, -1, True, "1", None, 1.0):
            with self.subTest(n=bad), self.assertRaises(cs.SlotError):
                cs.slot_file(self.out, bad)

    def test_empty_slot_cannot_become_active(self):
        with self.assertRaises(cs.SlotError):
            cs.set_active(self.out, 1)
        self.assertIsNone(cs.read_index(self.out)["active"])

    def test_active_slot_is_used_online_and_none_falls_back(self):
        cs.save_to_slot(self.out, 3, self.offline)
        cs.set_active(self.out, 3)
        self.assertEqual(cs.online_costume_file(self.out, self.offline), cs.slot_file(self.out, 3))
        cs.set_active(self.out, None)
        self.assertEqual(cs.online_costume_file(self.out, self.offline), self.offline)

    def test_active_slot_whose_copy_is_damaged_falls_back_to_the_offline_save(self):
        cs.save_to_slot(self.out, 1, self.offline)
        cs.set_active(self.out, 1)
        self.write(cs.slot_file(self.out, 1), b"damaged")
        self.assertEqual(cs.online_costume_file(self.out, self.offline), self.offline)

    def test_load_slot_backs_up_the_offline_save_first(self):
        cs.save_to_slot(self.out, 1, self.offline)
        self.write(self.offline, fake_save(9))              # the player changed the offline costume since
        backup = cs.load_slot(self.out, 1, self.offline)
        with open(self.offline, "rb") as f:
            loaded = f.read()
        self.assertEqual(loaded[cs.COSTUME_START:cs.COSTUME_END], fake_save(1)[cs.COSTUME_START:cs.COSTUME_END])
        with open(backup, "rb") as f:
            self.assertEqual(f.read(), fake_save(9))         # the whole old offline save is kept
        self.assertTrue(backup.startswith(os.path.join(self.out, "save-backups")))

    def test_load_changes_only_the_costume_blocks(self):
        # a slot with other bytes everywhere: money (+0x400), unlock byte (+0x4A), controller setup (+0x11) and
        # the tail after the costume blocks differ from the offline save; only the costume range may change
        slot = bytearray(fake_save(1))
        for i in (0x11, 0x4A, 0x400 + 8, cs.COSTUME_END, cs.SAVE_SIZE - 1):
            slot[i] = 0xEE
        cs.save_to_slot(self.out, 2, self.offline)
        with open(cs.slot_file(self.out, 2), "wb") as f:
            f.write(bytes(slot))
        offline = bytearray(fake_save(9))
        offline[0x11] = offline[0x4A] = offline[0x400 + 8] = offline[cs.SAVE_SIZE - 1] = 0x33
        with open(self.offline, "wb") as f:
            f.write(bytes(offline))
        cs.load_slot(self.out, 2, self.offline)
        with open(self.offline, "rb") as f:
            loaded = f.read()
        self.assertEqual(len(loaded), cs.SAVE_SIZE)
        self.assertEqual(loaded[:cs.COSTUME_START], bytes(offline[:cs.COSTUME_START]))
        self.assertEqual(loaded[cs.COSTUME_START:cs.COSTUME_END], bytes(slot[cs.COSTUME_START:cs.COSTUME_END]))
        self.assertEqual(loaded[cs.COSTUME_END:], bytes(offline[cs.COSTUME_END:]))
        self.assertEqual(loaded[0x11], 0x33)
        self.assertEqual(loaded[0x4A], 0x33)
        self.assertEqual(loaded[0x408], 0x33)

    def test_load_refused_without_an_offline_save(self):
        cs.save_to_slot(self.out, 1, self.offline)
        os.remove(self.offline)
        with self.assertRaises(cs.SlotError):
            cs.load_slot(self.out, 1, self.offline)
        self.assertFalse(os.path.exists(self.offline))

    def test_load_empty_slot_refused_and_offline_save_untouched(self):
        with self.assertRaises(cs.SlotError):
            cs.load_slot(self.out, 2, self.offline)
        with open(self.offline, "rb") as f:
            self.assertEqual(f.read(), fake_save(1))

    def test_names_are_short_and_single_line(self):
        cs.set_name(self.out, 1, "  Casual\n\tlook  ")
        self.assertEqual(cs.read_index(self.out)["names"], {"1": "Casual look"})
        cs.set_name(self.out, 1, "   ")
        self.assertEqual(cs.read_index(self.out)["names"], {})

    def test_damaged_index_reads_as_empty(self):
        os.makedirs(cs.folder(self.out))
        self.write(os.path.join(cs.folder(self.out), cs.INDEX), b"{not json")
        self.assertEqual(cs.read_index(self.out), {"active": None, "names": {}})
        with open(os.path.join(cs.folder(self.out), cs.INDEX), "w", encoding="utf-8") as f:
            json.dump({"active": 7, "names": {"9": "x"}}, f)
        self.assertEqual(cs.read_index(self.out), {"active": None, "names": {}})

    def test_state_rows(self):
        cs.save_to_slot(self.out, 2, self.offline)
        cs.set_active(self.out, 2)
        rows = cs.state(self.out)
        self.assertEqual([r["slot"] for r in rows], [1, 2, 3])
        self.assertEqual([r["saved"] for r in rows], [False, True, False])
        self.assertEqual([r["active"] for r in rows], [False, True, False])

    def test_failed_write_leaves_the_old_copy(self):
        cs.save_to_slot(self.out, 1, self.offline)
        with open(cs.slot_file(self.out, 1), "rb") as f:
            before = f.read()
        real_replace = os.replace

        def boom(src, dst):
            raise OSError("disk full")
        os.replace = boom
        try:
            with self.assertRaises(OSError):
                cs.save_to_slot(self.out, 1, self.offline)
        finally:
            os.replace = real_replace
        with open(cs.slot_file(self.out, 1), "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual([n for n in os.listdir(cs.folder(self.out)) if n.startswith(".tmp-")], [])

    def test_save_over_a_valid_copy_keeps_the_old_one_in_save_backups(self):
        cs.save_to_slot(self.out, 2, self.offline)
        self.write(self.offline, fake_save(7))
        cs.save_to_slot(self.out, 2, self.offline)
        with open(cs.slot_file(self.out, 2), "rb") as f:
            self.assertEqual(f.read(), fake_save(7))
        backups = os.listdir(os.path.join(self.out, "save-backups"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].startswith("costume-slot2-"))
        with open(os.path.join(self.out, "save-backups", backups[0]), "rb") as f:
            self.assertEqual(f.read(), fake_save(1))

    def test_first_save_into_an_empty_slot_makes_no_backup(self):
        cs.save_to_slot(self.out, 1, self.offline)
        self.assertFalse(os.path.exists(os.path.join(self.out, "save-backups")))

    def test_unreadable_index_refuses_writes_instead_of_dropping_the_active_slot(self):
        cs.save_to_slot(self.out, 1, self.offline)
        cs.set_active(self.out, 1)
        # the index exists but cannot be opened (here: it is a folder): a read fault, not a damaged file
        index = os.path.join(cs.folder(self.out), cs.INDEX)
        with open(index, "rb") as f:
            saved = f.read()
        os.remove(index)
        os.makedirs(index)
        try:
            self.assertEqual(cs.read_index(self.out), {"active": None, "names": {}})   # reads stay lenient
            with self.assertRaises(cs.SlotError):
                cs.set_name(self.out, 1, "x")
            with self.assertRaises(cs.SlotError):
                cs.set_active(self.out, None)
        finally:
            os.rmdir(index)
            with open(index, "wb") as f:
                f.write(saved)
        self.assertEqual(cs.read_index(self.out)["active"], 1)


class EnvWiringTests(unittest.TestCase):
    """core.costume_env: an online game reads the active slot, an offline one is left alone."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        self.offline = os.path.join(core.saves_dir(self.out), "NPUB30009-SYSNET", "SYS-DATA")
        os.makedirs(os.path.dirname(self.offline))
        with open(self.offline, "wb") as f:
            f.write(fake_save(1))

    def tearDown(self):
        self.tmp.cleanup()

    def test_online_without_slots_uses_the_offline_save(self):
        env = {"T5_NET_MODE": "host"}
        core.costume_env(self.out, env)
        self.assertEqual(env["T5_COSTUME_SAVE"], self.offline)

    def test_online_with_an_active_slot_uses_the_slot_copy(self):
        cs.save_to_slot(self.out, 3, self.offline)
        cs.set_active(self.out, 3)
        env = {"T5_NET_MODE": "join"}
        core.costume_env(self.out, env)
        self.assertEqual(env["T5_COSTUME_SAVE"], cs.slot_file(self.out, 3))

    def test_offline_and_explicit_overrides_untouched(self):
        cs.save_to_slot(self.out, 1, self.offline)
        cs.set_active(self.out, 1)
        env = {}
        core.costume_env(self.out, env)
        self.assertNotIn("T5_COSTUME_SAVE", env)
        env = {"T5_NET_MODE": "host", "T5_COSTUME_SAVE": "0"}
        core.costume_env(self.out, env)
        self.assertEqual(env["T5_COSTUME_SAVE"], "0")

    def test_controller_setup_stays_on_the_offline_save_when_a_slot_is_active(self):
        cs.save_to_slot(self.out, 3, self.offline)
        cs.set_active(self.out, 3)
        env = {"T5_NET_MODE": "join"}
        core.costume_env(self.out, env)
        self.assertEqual(env["T5_PAD_SETUP_SAVE"], self.offline)
        self.assertEqual(env["T5_COSTUME_SAVE"], cs.slot_file(self.out, 3))

    def test_an_explicit_controller_setup_save_is_kept(self):
        env = {"T5_NET_MODE": "host", "T5_PAD_SETUP_SAVE": "0"}
        core.costume_env(self.out, env)
        self.assertEqual(env["T5_PAD_SETUP_SAVE"], "0")


if __name__ == "__main__":
    unittest.main()
