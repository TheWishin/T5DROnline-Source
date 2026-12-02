"""The lobby chat shows who wrote what (1.1.7, from player feedback): each sender's name in bold in a colour of
their own (from the name: the same on every PC), your own in the accent colour, above their lines and again when
another sender comes between; the launcher's and the server's lines muted. A real server, a second client and the
Online tab in a real Tk main loop."""
import queue
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_tk_tab import TkBase, tk
from util import client

from t5lobby import chat, i18n
from t5lobby.proto import LobbyError

try:
    from t5lobby import theme, tk_views
    from t5lobby.tk_tab import OnlineTab, _work
except ImportError:      # pragma: no cover
    tk = None


@unittest.skipIf(tk is None, "no tkinter")
class ChatSendWithoutTk(unittest.TestCase):
    """Exercise send callbacks without a Tcl interpreter, sockets or a game.

    Importing the production controller still requires the tkinter module.
    """

    def setUp(self):
        self.tab = OnlineTab.__new__(OnlineTab)
        self.draft = "  hello @Rival  "
        self.tab.chat_var = Mock()
        self.tab.chat_var.get.side_effect = lambda: self.draft
        self.tab.chat_var.set.side_effect = lambda text: setattr(self, "draft", text)
        self.tab.chat_entry = Mock()
        self.tab.chat_log = Mock()
        self.tab.client = SimpleNamespace(chat_checked=Mock())
        self.tab.call = Mock()

    def test_send_returns_focus_and_consumes_return_without_clearing_pending_draft(self):
        result = self.tab.do_chat()
        self.tab.chat_entry.focus_set.assert_called_once_with()
        self.assertEqual(result, "break")
        self.assertEqual(self.draft, "  hello @Rival  ")
        self.assertEqual(self.tab.call.call_args.args, (self.tab.client.chat_checked, "hello @Rival"))

    def test_repeated_submit_before_reply_sends_once(self):
        self.tab.do_chat()
        self.assertEqual(self.tab.do_chat(), "break")
        self.tab.call.assert_called_once()
        self.assertEqual(self.tab.call.call_args.args,
                         (self.tab.client.chat_checked, "hello @Rival"))
        self.assertEqual(self.draft, "  hello @Rival  ")

    def test_edit_while_pending_is_preserved_and_can_send_after_reply(self):
        self.tab.do_chat()
        done = self.tab.call.call_args.kwargs["then"]
        self.draft = "next message"
        self.tab.do_chat()
        self.tab.call.assert_called_once()
        done({})
        self.assertEqual(self.draft, "next message")
        self.tab.do_chat()
        self.assertEqual(self.tab.call.call_count, 2)
        self.assertEqual(self.tab.call.call_args.args, (self.tab.client.chat_checked, "next message"))
        self.tab.call.call_args.kwargs["then"]({})
        self.assertEqual(self.draft, "")

    def test_failed_send_can_retry(self):
        self.tab.do_chat()
        self.tab.call.call_args.kwargs["fail"]()
        self.tab.do_chat()
        self.assertEqual(self.tab.call.call_count, 2)
        self.assertEqual(self.draft, "  hello @Rival  ")

    def test_lost_answer_keeps_draft_and_says_it_may_already_be_in_chat(self):
        note = i18n.t("Not confirmed: the line may already be in the chat. Send it again only if it is missing.")
        for code, shows_note in (("timeout", True), ("disconnected", True), ("refused", False)):
            with self.subTest(code=code):
                self.tab.chat_line = Mock()
                self.tab.do_chat()
                fail = self.tab.call.call_args.kwargs["fail"]
                self.tab._last_call_error = LobbyError(code, "test")
                fail()
                self.assertEqual(self.draft, "  hello @Rival  ")
                said = [c.args[0] for c in self.tab.chat_line.call_args_list]
                self.assertEqual(note in said, shows_note)
                self.assertIsNone(self.tab._chat_pending)

    def test_real_worker_failure_carries_the_code_the_note_needs(self):
        # The note reads the error code from the worker's real failure value (not a hand-made exception).
        import queue
        from t5lobby import tk_tab as tab_module
        for code in ("timeout", "disconnected", "refused"):
            with self.subTest(code=code):
                results = queue.Queue()

                def boom(code=code):
                    raise LobbyError(code, "test")

                tab_module._work(results, "k", boom, ())
                key, ok, value = results.get_nowait()
                self.assertFalse(ok)
                self.assertIsInstance(value, str)
                self.assertEqual(value.code, code)

    def test_obsolete_callbacks_cannot_unlock_replacement_send(self):
        self.tab.do_chat()
        old = self.tab.call.call_args.kwargs
        self.tab.client = SimpleNamespace(chat_checked=Mock())
        self.tab.do_chat()
        replacement = self.tab.call.call_args.kwargs["then"]
        old["then"]({})
        old["fail"]()
        self.tab.do_chat()
        self.assertEqual(self.tab.call.call_count, 2)
        self.assertEqual(self.draft, "  hello @Rival  ")
        replacement({})
        self.assertEqual(self.draft, "")

    def test_lobby_reset_disconnect_logout_and_close_drop_pending_send(self):
        for action in ("reset", "disconnect", "logout", "close"):
            with self.subTest(action=action):
                tab = Mock()
                tab.chat_var.get.return_value = "draft"
                tab.client.session = None
                tab._chat_pending = None
                tab._closed, tab._after, tab.driver, tab.pad = False, None, None, None
                tab.spec.on_event.return_value = False
                for name in ("tv_friends", "tv_requests", "tv_players", "tv_rooms"):
                    getattr(tab, name).get_children.return_value = []
                tab._reset_lobby_view.side_effect = lambda: OnlineTab._reset_lobby_view(tab)
                OnlineTab.do_chat(tab)
                done = tab.call.call_args.kwargs["then"]
                self.assertIsNotNone(tab._chat_pending)
                if action == "reset":
                    tab._reset_lobby_view()
                elif action == "disconnect":
                    OnlineTab.on_event(tab, {"t": "disconnected", "reason": "test disconnect"})
                elif action == "logout":
                    with patch("t5lobby.tk_tab.threading.Thread"):
                        OnlineTab.do_logout(tab)
                else:
                    OnlineTab.on_close(tab)
                self.assertIsNone(tab._chat_pending)
                done({})
                tab.chat_var.set.assert_not_called()

    def build_chat_view(self):
        # Run the production view builder with inert widgets, then its actual
        # callbacks and do_chat: no Tcl interpreter or display is needed.
        tab = self.tab
        tab.actions, tab.action_text = {}, {}
        tab.chal, tab.private_chat, tab.rooms_ui, tab.spec = (Mock() for _ in range(4))
        view = SimpleNamespace(
            tab=tab, px=lambda value: value, card=Mock(return_value=Mock()),
            body=Mock(return_value=Mock()), section_head=Mock(return_value=(Mock(), Mock())),
            tree=Mock(return_value=(Mock(), Mock())),
            th=SimpleNamespace(fonts=dict(body="body", bold="bold", small="small")))
        entry, font = Mock(), Mock()
        font.measure.return_value = 10
        with patch.object(tk_views.tk, "StringVar"), patch.object(tk_views.tk, "Text"), \
                patch.object(tk_views.ttk, "Entry", return_value=entry), \
                patch.object(tk_views.ttk, "Button") as buttons, \
                patch.object(tk_views.ttk, "Label"), patch.object(tk_views.ttk, "Style"), \
                patch.object(tk_views.tkfont, "Font", return_value=font):
            tk_views.OnlineView._build_lobby_page(view, Mock())
        bindings = {call.args[0]: call.args[1] for call in entry.bind.call_args_list}
        send = next(call.kwargs["command"] for call in buttons.call_args_list
                    if call.kwargs.get("text") == i18n.t("Send"))
        self.assertIs(tab.chat_entry, entry)
        self.assertEqual(bindings["<Tab>"], tab.complete_mention)
        return entry, bindings, send

    def test_pending_different_draft_shows_system_line_without_another_send(self):
        entry, bindings, send = self.build_chat_view()
        tab = self.tab
        # Dispatch the client call, keeping its reply pending like the worker.
        tab.call.side_effect = lambda fn, *args, **_callbacks: fn(*args)
        for route, submit in (("Return", lambda: bindings["<Return>"](Mock())), ("Send", send)):
            with self.subTest(route=route):
                self.draft = "first message"
                tab.do_chat()
                done = tab.call.call_args.kwargs["then"]
                tab.chat_log.insert.assert_not_called()
                self.draft = "different message"
                entry.focus_set.reset_mock()

                self.assertEqual(submit(), "break")
                tab.call.assert_called_once()
                tab.client.chat_checked.assert_called_once_with("first message")
                tab.chat_log.insert.assert_called_once_with(
                    "end", i18n.t("Still sending the last message...") + "\n", ("chat_sys",))
                self.assertEqual(self.draft, "different message")
                entry.focus_set.assert_called_once_with()
                done({})
                self.assertEqual(self.draft, "different message")
                tab.call.reset_mock()
                tab.client.chat_checked.reset_mock()
                tab.chat_log.reset_mock()

    def test_view_return_and_send_share_entry_focus_and_accepted_clear(self):
        entry, bindings, send = self.build_chat_view()
        tab = self.tab
        for route, submit in (("Return", lambda: bindings["<Return>"](Mock())), ("Send", send)):
            with self.subTest(route=route):
                self.draft = route + " @Rival"
                tab.call.reset_mock()
                entry.focus_set.reset_mock()
                self.assertEqual(submit(), "break")
                entry.focus_set.assert_called_once_with()
                tab.call.assert_called_once()
                self.assertEqual(tab.call.call_args.args, (tab.client.chat_checked, self.draft))
                tab.call.call_args.kwargs["then"]({})
                self.assertEqual(self.draft, "")
                entry.focus_set.assert_called_once_with()

    def test_acceptance_clears_draft_without_stealing_focus_later(self):
        self.tab.do_chat()
        self.tab.chat_entry.focus_set.reset_mock()
        self.tab.call.call_args.kwargs["then"]({})
        self.assertEqual(self.draft, "")
        self.tab.chat_entry.focus_set.assert_not_called()

    def test_refusal_leaves_draft_intact(self):
        self.tab.client.chat_checked.side_effect = LobbyError("chat_refused", "Message refused")
        self.tab.do_chat()
        args, callbacks = self.tab.call.call_args
        tab = self.tab
        tab._closed, tab._after, tab.driver = False, None, None
        tab.parent, tab.view = Mock(), Mock()
        tab.ui_q, tab.results_q, tab.fw_q = (queue.Queue() for _ in range(3))
        tab._callbacks = {1: (callbacks["then"], callbacks.get("fail"))}
        tab.client.events, tab.client.my_room = queue.Queue(), None
        tab.spec, tab.casual, tab.room_watch, tab.rooms_ui, tab.tours = (Mock() for _ in range(5))
        for name in ("status", "_coexist_tick", "_set_actions", "_tick_ready", "_tick_set",
                     "_invite_wait_tick", "_relogin_tick", "_presence_tick", "_show_notice",
                     "_pad_tick", "_records_tick"):
            setattr(tab, name, Mock())
        # A real refused client call enters the production worker result queue,
        # then the production poll dispatches failure rather than acceptance.
        _work(tab.results_q, 1, args[0], args[1:])
        OnlineTab._poll(tab)
        tab.client.chat_checked.assert_called_once_with("hello @Rival")
        tab.status.assert_called_once_with("Lobby: Message refused", error=True)
        self.assertEqual(self.draft, "  hello @Rival  ")

    def test_empty_or_disconnected_send_keeps_input(self):
        for draft, client in ((" \t ", self.tab.client), ("hello", None)):
            with self.subTest(draft=draft, client=client):
                self.draft, self.tab.client = draft, client
                self.tab.chat_entry.focus_set.reset_mock()
                self.assertEqual(self.tab.do_chat(), "break")
                self.assertEqual(self.draft, draft)
                self.tab.call.assert_not_called()
                self.tab.chat_entry.focus_set.assert_called_once_with()

    def test_late_acceptance_preserves_edits_and_replaced_session(self):
        for changed in ("text", "client"):
            with self.subTest(changed=changed):
                self.setUp()
                self.tab.do_chat()
                done = self.tab.call.call_args.kwargs["then"]
                if changed == "text":
                    self.draft += "next"
                else:
                    self.tab.client = SimpleNamespace(chat_checked=Mock())
                current = self.draft
                done({})
                self.assertEqual(self.draft, current)

    def test_accepted_draft_policy_preserves_even_whitespace_edits(self):
        submitted = "  /command @Rival  "
        self.assertEqual(chat.draft_after_send(submitted, submitted), "")
        for current in ("next line", submitted + " ", ""):
            with self.subTest(current=current):
                self.assertEqual(chat.draft_after_send(current, submitted), current)


@unittest.skipIf(tk is None, "no tkinter")
class ChatLook(TkBase):
    def test_names_colours_and_groups(self):
        tab = self.tab
        tab.server_var.set(self.s.addr)
        tab.name_var.set("Tester")
        tab.do_login("guest")
        self.pump(lambda: tab.client is not None and tab.client.me is not None)
        me = tab.client.me["name"]
        self.other = client(self.s, "Rival")
        tab.chat_line("Hosting. Friends paste this as their Server (copied to the clipboard):\n  203.0.113.7:7781")

        exchange = [(True, "anyone up for ranked?"), (True, "I main Hwoarang"),
                    (False, "me! give me a sec"), (False, "loading the game"),
                    (True, "gg, again?")]
        t_end = time.monotonic() + 15

        def say_next(index=0):
            if time.monotonic() > t_end:
                return
            # Wait for delivery and the Tk-thread reply before the next send.
            # Fixed timers could submit the next line while a send is pending.
            if index and (exchange[index - 1][1] not in tab.chat_log.get("1.0", "end")
                          or tab._chat_pending is not None):
                self.root.after(20, lambda: say_next(index))
                return
            if index == len(exchange):
                return
            mine, text = exchange[index]
            if mine:
                tab.chat_var.set(text)
                tab.do_chat()
            else:
                self.other.chat(text)
            self.root.after(20, lambda: say_next(index + 1))

        # A real main loop: the lines go through the server and return as events.
        self.root.after(50, say_next)

        def poll():
            text = tab.chat_log.get("1.0", "end")
            if text.count("\n") >= 10 or time.monotonic() > t_end:
                self.root.quit()
            else:
                self.root.after(50, poll)
        self.root.after(100, poll)
        self.root.mainloop()

        lines = tab.chat_log.get("1.0", "end-1c").split("\n")
        self.assertEqual(lines, ["Hosting. Friends paste this as their Server (copied to the clipboard):",
                                 "  203.0.113.7:7781",
                                 me, "anyone up for ranked?", "I main Hwoarang",
                                 "Rival  [" + i18n.t("Mute") + "]", "me! give me a sec", "loading the game",
                                 me, "gg, again?", ""])
        log = tab.chat_log

        def tags(line_no):
            return set(log.tag_names(f"{line_no}.0"))
        self.assertIn("chat_sys", tags(1))
        self.assertIn("chat_sys", tags(2))
        for head in (3, 6, 9):
            self.assertIn("chat_head", tags(head))
        for msg in (4, 5, 7, 8, 10):
            self.assertEqual({t for t in tags(msg) if t.startswith("chat_")}, {"chat_msg"})
        mine = [t for t in tags(3) if t.startswith("chat_name_")]
        rival = [t for t in tags(6) if t.startswith("chat_name_")]
        self.assertEqual(log.tag_cget(mine[0], "foreground"), theme.C["accent_hi"])         # you: the accent
        self.assertEqual(log.tag_cget(rival[0], "foreground"), theme.name_color("Rival"))    # them: their colour
        self.assertEqual(tags(9), tags(3))                                                   # the same for you again
        # The action belongs to the other sender's header, without changing their name colour or message tags.
        action = "mute_action_" + "Rival".lower().encode("utf-8").hex()
        header_end = len("Rival  [" + i18n.t("Mute") + "]")
        self.assertEqual(tuple(map(str, log.tag_ranges(action))), ("6.5", f"6.{header_end}"))
        # bold names, muted system lines, space before another sender
        self.assertEqual(str(log.tag_cget("chat_head", "font")), str(tab.view.th.fonts["bold"]))
        self.assertEqual(log.tag_cget("chat_sys", "foreground"), theme.C["muted"])
        self.assertGreater(int(log.tag_cget("chat_head", "spacing1")), 0)

    def test_name_colours(self):
        names = ["Rival", "Mika", "Tester", "jin_main_99", "가나다", "テスト", "Ünal", "x", "A" * 40]
        for n in names:
            c = theme.name_color(n)
            self.assertEqual(c, theme.name_color(n))                                 # stable
            self.assertEqual(c, theme.name_color(" " + n.upper() + " ") if n.isascii() else c)   # case, spaces
            self.assertGreaterEqual(theme.contrast(c, theme.C["surface"]), 4.5, n)   # readable on the card
            self.assertNotEqual(c, theme.C["accent_hi"])
        many = {theme.name_color(f"player{i}") for i in range(40)}
        self.assertGreater(len(many), 25)                                            # players look different


class ChatHeadersWithoutServer(unittest.TestCase):
    def test_other_sender_has_one_mute_action_per_group_and_self_has_none(self):
        from unittest.mock import Mock, patch
        from test_mute_lobby_ui import controller

        tab, _ = controller()
        tab.chat_line("first", sender="Rival")
        tab.chat_line("second", sender="Rival")
        tab.chat_line("reply", sender="Tester")
        rendered = "".join(call.args[1] for call in tab.chat_log.insert.call_args_list)
        self.assertEqual(rendered, "Rival  [Mute]\nfirst\nsecond\nTester\nreply\n")
        tab.chat_log.tag_bind.assert_called_once()
        with patch.object(tab, "toggle_mute") as toggle:
            tab.chat_log.tag_bind.call_args.args[2](Mock())
            toggle.assert_called_once_with("Rival")


if __name__ == "__main__":
    unittest.main()
