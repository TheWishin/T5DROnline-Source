"""Database construction must finish before the lobby fixture's listener deadline."""
import ast
import asyncio
from pathlib import Path
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock

from helpers import ROOT


def fixture_class(factory):
    # Exercise the actual fixture with real threads/loops and a stand-in server;
    # importing lobby's util would mutate discovery's module search path.
    path = Path(ROOT, "lobby", "tests", "util.py")
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "ServerThread")
    namespace = dict(asyncio=asyncio, threading=threading, time=time, FAST={}, FAST_NEW={},
                     Config=lambda **kwargs: kwargs, LobbyServer=factory,
                     proto=SimpleNamespace(new_event_loop=asyncio.new_event_loop))
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["ServerThread"]


class StartupSynchronization(unittest.TestCase):
    def fixture(self, factory):
        harness = fixture_class(factory)()
        self.addCleanup(self.close, harness)
        return harness

    @staticmethod
    def close(harness):
        if harness.thread.is_alive():
            harness.loop.call_soon_threadsafe(harness.loop.stop)
            harness.thread.join(2)
        if not harness.thread.is_alive() and not harness.loop.is_closed():
            harness.loop.close()

    def test_constructor_finishes_before_listener_deadline(self):
        release = threading.Event()
        finished = threading.Event()

        class SlowConstructor:
            def __init__(self, cfg):
                release.wait()
                finished.set()

            async def start(self):
                await asyncio.sleep(0)

            async def stop(self):
                pass

        harness = self.fixture(SlowConstructor)
        constructed_wait = harness._constructed.wait
        ready_wait = harness._ready.wait

        def complete_constructor(*args, **kwargs):
            release.set()
            return constructed_wait(*args, **kwargs)

        def listener_wait(timeout):
            self.assertTrue(finished.is_set(), "listener deadline includes database construction")
            self.assertEqual(timeout, 10)
            return ready_wait(timeout)

        try:
            with mock.patch.object(harness._constructed, "wait", side_effect=complete_constructor), \
                    mock.patch.object(harness._ready, "wait", side_effect=listener_wait):
                harness.start()
                harness.stop()
        finally:
            release.set()

    def test_constructor_failure_signals_completion_and_preserves_cause(self):
        error = OSError("synthetic database initialization failure")
        harness = self.fixture(mock.Mock(side_effect=error))
        with self.assertRaisesRegex(RuntimeError, str(error)) as raised:
            harness.start()
        self.assertIs(raised.exception.__cause__, error)
        self.assertTrue(harness._constructed.is_set())
        self.assertFalse(harness.thread.is_alive())
        self.assertTrue(harness.loop.is_closed())

    def test_async_listener_start_keeps_its_ten_second_bound(self):
        class Server:
            def __init__(self, cfg):
                pass

            async def start(self):
                await asyncio.sleep(0)

        harness = self.fixture(Server)
        with mock.patch.object(harness._ready, "wait", return_value=False) as wait:
            with self.assertRaisesRegex(RuntimeError, "server did not start"):
                harness.start()
        wait.assert_called_once_with(10)
        self.assertTrue(harness._ready.wait(10))
