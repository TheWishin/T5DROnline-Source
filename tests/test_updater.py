"""The launcher's self-update (launcher/updater.py, README "Updating"): version order, the URL
allow-list, the release check and its cache, download + SHA-256 check + unpack, the swap with
rollback, the detached swap step, and that the player's native folder is never touched.
No network: the lobby client and GitHub opener are fakes here."""
import asyncio
import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from unittest import mock

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "launcher"))
import updater  # noqa: E402
import release_sig  # noqa: E402

SCRIPT_EXT = (".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".hta")


def tree(d):
    """{relative path: bytes} of every file below d."""
    out = {}
    for dp, _, fns in os.walk(d):
        for f in fns:
            p = os.path.join(dp, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, d).replace("\\", "/")] = fh.read()
    return out


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb" if isinstance(data, bytes) else "w") as f:
        f.write(data)


def make_install(d, version="1.0.0"):
    """A fake release folder plus the player's files."""
    for rel, data in {
        "release.json": json.dumps({"version": version}),
        "T5DR Online.exe": b"MZ old stub",
        "launcher/t5dr_launcher.pyw": "# old launcher\n",
        "launcher/updater.py": "# old updater\n",
        "python/pythonw.exe": b"MZ old python",
        "python/Lib/os.py": "# old\n",
        "tools/build_game.py": "# old\n",
        "tools/old_only.py": "# removed in the new release\n",
        "runtime/t5dr.exe": b"MZ old runtime",
        "docs/TROUBLESHOOTING.md": "old\n",
        "README.txt": "old\n",
        # the player's files
        "native/gamedata/dev_hdd0/home/00000001/savedata/SAVE/DATA.BIN": b"my save",
        "native/build/t5dr_build.json": json.dumps({"code_id": "aaaaaaaaaaaaaaaa"}),
        "native/logs/game-20261018-120000.log": "log\n",
        "launcher.json": json.dumps({"nickname": "Wishin"}),
        "launcher.log": "log\n",
        "my game.pkg": b"\x7fPKG not really",
    }.items():
        write(os.path.join(d, rel), data)


NEW_FILES = {
    "release.json": None,                      # filled with the version
    "T5DR Online.exe": b"MZ new stub",
    "launcher/t5dr_launcher.pyw": "# new launcher\n",
    "launcher/updater.py": "# new updater\n",
    "python/pythonw.exe": b"MZ new python",
    "python/Lib/os.py": "# new\n",
    "tools/build_game.py": "# new\n",
    "runtime/t5dr.exe": b"MZ new runtime",
    "docs/TROUBLESHOOTING.md": "new\n",
    "README.txt": "new\n",
    "lobby/t5lobby/client.py": "# new folder\n",
}


def make_new(d, version="1.0.1"):
    for rel, data in NEW_FILES.items():
        write(os.path.join(d, rel), json.dumps({"version": version}) if data is None else data)


def make_zip(version="1.0.1", extra=None, top=None, inner_version=None):
    top = top or f"T5DR-Online-{version}"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel, data in NEW_FILES.items():
            zf.writestr(f"{top}/{rel}", json.dumps({"version": inner_version or version}) if data is None else data)
        for name, data in (extra or {}).items():
            zf.writestr(name, data)
    return buf.getvalue()


def release(version="1.0.1", zip_bytes=b"", sums=None, api_digest="auto", code_id=None, sig=None):
    """(GitHub's API answer, {url: bytes}). sig: the bytes of a SHA256SUMS.sig asset, a seed (32 bytes:
    sign this release with it), or None (no signature asset)."""
    zname = f"T5DR-Online-{version}.zip"
    digest = hashlib.sha256(zip_bytes).hexdigest()
    sums = f"{digest}  {zname}\n" if sums is None else sums
    base = f"https://github.com/TheWishin/T5DROnline/releases/download/v{version}/"
    if isinstance(sig, bytes) and len(sig) == 32:
        sig = release_sig.make_sig_file(sig, version, sums.encode()).encode()
    data = {
        "tag_name": f"v{version}", "name": f"T5DR Online {version}", "draft": False, "prerelease": False,
        "html_url": f"https://github.com/TheWishin/T5DROnline/releases/tag/v{version}",
        "published_at": "2026-10-20T10:00:00Z",
        "body": ("**New.**\n\n### Game\n- [fixed](https://example.invalid) `rematch`\n\n---\n\n### Download\n\n"
                 "| | |\n|---|---|\n" + (f"| Code ID | `{code_id}` |\n" if code_id else "")),
        "assets": [
            {"name": "SHA256SUMS", "size": len(sums), "state": "uploaded", "browser_download_url": base + "SHA256SUMS"},
            {"name": zname, "size": len(zip_bytes), "state": "uploaded", "browser_download_url": base + zname,
             "digest": None if api_digest is None else "sha256:" + (digest if api_digest == "auto" else api_digest)},
        ],
    }
    files = {base + "SHA256SUMS": sums.encode(), base + zname: zip_bytes}
    if sig is not None:
        data["assets"].append({"name": "SHA256SUMS.sig", "size": len(sig), "state": "uploaded",
                               "browser_download_url": base + "SHA256SUMS.sig"})
        files[base + "SHA256SUMS.sig"] = sig
    return data, files


class FakeResponse(io.BytesIO):
    def __init__(self, body, headers=None):
        super().__init__(body)
        self.headers = headers or {}

    def geturl(self):
        return ""


class FakeGitHub:
    """Stands in for updater.open_url: serves bytes per URL, and insists on the allow-list."""

    def __init__(self, files=None, api=None, api_status=200, api_headers=None):
        self.files = dict(files or {})
        self.api = api
        self.api_status = api_status
        self.api_headers = api_headers or {"ETag": 'W/"1"'}
        self.calls = []

    def __call__(self, url, headers=None, kind="download", timeout=None):
        assert updater.url_allowed(url, kind), (url, kind)
        self.calls.append((url, dict(headers or {})))
        if kind == "api":
            if isinstance(self.api_status, Exception):
                raise self.api_status
            if self.api_status != 200:
                raise urllib.error.HTTPError(url, self.api_status, "x", self.api_headers, io.BytesIO(b""))
            return FakeResponse(json.dumps(self.api).encode(), self.api_headers)
        if url not in self.files:
            raise urllib.error.HTTPError(url, 404, "not found", {}, io.BytesIO(b""))
        body = self.files[url]
        return FakeResponse(body, {"Content-Length": str(len(body))})


# --------------------------------------------------------------------------- versions

class Versions(unittest.TestCase):
    def test_order(self):
        order = ["0.1.0-preview", "0.1.8-preview", "0.1.9-preview", "1.0.0-preview", "1.0.0-preview.2",
                 "1.0.0-rc1", "1.0.0-rc2", "1.0.0-rc10", "1.0.0", "1.0.1-preview", "1.0.1", "1.1.0", "2.0.0"]
        keys = [updater.version_key(v) for v in order]
        self.assertNotIn(None, keys)
        self.assertEqual(keys, sorted(keys))
        for a, b in zip(order, order[1:]):
            self.assertTrue(updater.is_newer(b, a), (b, a))
            self.assertFalse(updater.is_newer(a, b), (a, b))

    def test_equal_v_prefix_and_build_metadata(self):
        self.assertFalse(updater.is_newer("v1.0.0", "1.0.0"))
        self.assertFalse(updater.is_newer("1.0.0+abc", "1.0.0"))
        self.assertTrue(updater.is_newer("v1.0.1", "1.0.0"))
        self.assertTrue(updater.is_newer("1.0.0", "1.0.0-preview"))   # a release beats its preview
        self.assertTrue(updater.is_newer("0.1.10-preview", "0.1.9-preview"))

    def test_dev_and_garbage_never_update(self):
        for local in ("dev", "", None, "1.0", "latest"):
            self.assertFalse(updater.is_newer("9.9.9", local), local)
        for remote in ("", "v", "1.0", "nightly", "1.0.0-", "1.0.0-a..b"):
            self.assertFalse(updater.is_newer(remote, "0.0.1"), remote)

    def test_local_version_from_release_json(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(updater.local_version(d), "dev")
            write(os.path.join(d, "release.json"), json.dumps({"version": "1.0.0"}))
            self.assertEqual(updater.local_version(d), "1.0.0")
            self.assertFalse(updater.is_release_install(d))          # no bundled Python
            write(os.path.join(d, "python", "pythonw.exe"), b"x")
            self.assertTrue(updater.is_release_install(d))


# --------------------------------------------------------------------------- URLs

class AllowList(unittest.TestCase):
    GOOD = [
        ("https://github.com/TheWishin/T5DROnline/releases/download/v1.0.0/T5DR-Online-1.0.0.zip", "download"),
        ("https://github.com/thewishin/t5dronline/releases/download/v1.0.0/SHA256SUMS", "download"),
        ("https://objects.githubusercontent.com/github-production-release-asset-2e65be/1423117739/654012155"
         "?X-Amz-Algorithm=AWS4-HMAC-SHA256", "download"),
        ("https://release-assets.githubusercontent.com/github-production-release-asset/1423117739/"
         "5aab6979-b9fd-41ef-9425-589f4cbb3ed1?sp=r&sv=2018-11-09&rscd=attachment", "download"),
        ("https://api.github.com/repos/TheWishin/T5DROnline/releases/latest", "api"),
        ("https://github.com/TheWishin/T5DROnline/releases/tag/v1.0.0", "page"),
    ]
    BAD = [
        ("http://github.com/TheWishin/T5DROnline/releases/download/v1/x.zip", "download"),       # not https
        ("https://github.com/TheWishin/T5DROnline-Dev/releases/download/v1/x.zip", "download"),  # private repo
        ("https://github.com/Someone/T5DROnline/releases/download/v1/x.zip", "download"),
        ("https://github.com/TheWishin/T5DROnline/archive/refs/tags/v1.zip", "download"),        # not a release file
        ("https://github.com/TheWishin/T5DROnline/releases/download/../../../evil/x.zip", "download"),
        ("https://github.com/TheWishin/T5DROnline/releases/download/v1/%2e%2e/x", "download"),
        ("https://github.com.evil.example/TheWishin/T5DROnline/releases/download/v1/x.zip", "download"),
        ("https://github.com@evil.example/TheWishin/T5DROnline/releases/download/v1/x.zip", "download"),
        ("https://user:pw@github.com/TheWishin/T5DROnline/releases/download/v1/x.zip", "download"),
        ("https://github.com:8443/TheWishin/T5DROnline/releases/download/v1/x.zip", "download"),
        ("https://objects.githubusercontent.com/github-production-release-asset-2e65be/999/1", "download"),
        ("https://release-assets.githubusercontent.com/github-production-release-asset/999/uuid", "download"),
        ("https://objects.githubusercontent.com.evil.example/github-production-release-asset-2e65be/"
         "1423117739/1", "download"),
        ("https://raw.githubusercontent.com/TheWishin/T5DROnline/main/x.zip", "download"),
        ("https://evil.example/TheWishin/T5DROnline/releases/download/v1/x.zip", "download"),
        ("https://api.github.com/repos/TheWishin/T5DROnline/releases/latest", "download"),        # API is not a file
        ("https://api.github.com/repos/Other/T5DROnline/releases/latest", "api"),
        ("https://github.com/TheWishin/T5DROnline/releases/download/v1/x.zip", "api"),
        ("https://evil.example/", "page"),
        ("file:///C:/x.zip", "download"),
        ("", "download"),
        ("https://[::1/x", "download"),
    ]

    def test_allowed(self):
        for url, kind in self.GOOD:
            self.assertTrue(updater.url_allowed(url, kind), url)

    def test_refused(self):
        for url, kind in self.BAD:
            self.assertFalse(updater.url_allowed(url, kind), url)

    def test_redirect_to_another_host_is_refused(self):
        h = updater._CheckedRedirects("download")
        req = urllib.request.Request("https://github.com/TheWishin/T5DROnline/releases/download/v1/x.zip")
        with self.assertRaises(updater.UpdateError):
            h.redirect_request(req, None, 302, "Found", {}, "https://evil.example/x.zip")
        with self.assertRaises(updater.UpdateError):
            h.redirect_request(req, None, 302, "Found", {}, "http://objects.githubusercontent.com/"
                                                           "github-production-release-asset-2e65be/1423117739/1")
        ok = h.redirect_request(req, None, 302, "Found", {}, self.GOOD[3][0])
        self.assertTrue(ok.full_url.startswith("https://release-assets.githubusercontent.com/"))

    def test_open_url_refuses_before_connecting(self):
        with mock.patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("connected")):
            with self.assertRaises(updater.UpdateError):
                updater.open_url("https://evil.example/x.zip")



# --------------------------------------------------------------------------- the release and the check

class Release(unittest.TestCase):
    def test_parse(self):
        data, _ = release("1.0.1", b"zipbytes", code_id="0123456789abcdef")
        rel = updater.parse_release(data)
        self.assertEqual(rel["version"], "1.0.1")
        self.assertEqual(rel["zip"]["name"], "T5DR-Online-1.0.1.zip")
        self.assertEqual(rel["zip"]["sha256"], hashlib.sha256(b"zipbytes").hexdigest())
        self.assertEqual(rel["code_id"], "0123456789abcdef")
        self.assertIn("• fixed rematch", rel["notes"])
        self.assertNotIn("Download", rel["notes"])                 # the facts after '---' are cut
        self.assertNotIn("https://example.invalid", rel["notes"])

    def test_refused_releases(self):
        data, _ = release("1.0.1", b"z")
        for change in (lambda d: d.update(draft=True),                       # a draft is never offered
                       lambda d: d.update(tag_name="nightly"),
                       lambda d: d.update(assets=[a for a in d["assets"] if a["name"] != "SHA256SUMS"]),
                       lambda d: d.update(assets=[a for a in d["assets"] if a["name"] == "SHA256SUMS"]),
                       lambda d: d["assets"][1].update(browser_download_url="https://evil.example/x.zip"),
                       lambda d: d["assets"][0].update(state="starter")):
            d = json.loads(json.dumps(data))
            change(d)
            with self.assertRaises(updater.UpdateError):
                updater.parse_release(d)

    def test_notes_are_reflowed(self):
        # 1.1.7: the CHANGELOG wraps at 120 characters; 1.1.6's update window kept those breaks, so its lines broke
        # in the middle. Every paragraph and list item is one line now (the window wraps it); headings, lists and
        # the blank lines between paragraphs stay. With the real notes of 1.1.6 and 1.1.5.
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import release_notes
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
            changelog = f.read()
        six = updater.notes_summary(release_notes.find_section(changelog, "1.1.6"), max_chars=10 ** 6)
        lines = six.split("\n")
        self.assertTrue(lines[0].startswith("Hotfix: the 1.1.5 launcher closed right after it started. On a PC"))
        self.assertTrue(lines[0].endswith("as before 1.1.5). Nothing else changed."), lines[0])
        self.assertEqual(lines[1], "")
        self.assertTrue(lines[2].startswith("Stuck on 1.1.5?") and lines[2].endswith("as the launcher asks."))
        self.assertIn("Launcher", lines)
        items = [x for x in lines if x.startswith("• ")]
        self.assertEqual(len(items), 3)
        self.assertTrue(items[0].endswith("A test runs the check with the release's pkg_extract.py."), items[0])
        self.assertNotIn("**", six)
        self.assertNotIn("`", six)
        five = updater.notes_summary(release_notes.find_section(changelog, "1.1.5"), max_lines=10 ** 4,
                                     max_chars=10 ** 6)
        body = release_notes.find_section(changelog, "1.1.5")
        n_items = sum(1 for x in body.split("\n") if x.startswith("- "))
        self.assertEqual(sum(1 for x in five.split("\n") if x.startswith("• ")), n_items)
        for x in five.split("\n"):                              # no line ends in the middle of a sentence
            if x and not x.endswith((".", ":", ")", "!", "?", '"', "…")) and x not in ("Online", "Offline"):
                self.assertFalse(x.startswith("• ") or len(x) > 60, x)
        # numbered lists and a list right after a paragraph
        text = updater.notes_summary("Intro line one\ncontinues here.\n- first\n  wrapped\n1. one\n2. two\n\nEnd.")
        self.assertEqual(text, "Intro line one continues here.\n\n• first wrapped\n1. one\n2. two\n\nEnd.")

    def test_notes_are_cut(self):
        text = updater.notes_summary("\n".join(f"- line {i}" for i in range(200)))
        self.assertTrue(text.endswith("…"))
        self.assertLessEqual(text.count("\n"), updater.CHECK_INTERVAL)

    def test_sums(self):
        h = "ab" * 32
        self.assertEqual(updater.parse_sums(f"{h}  T5DR-Online-1.0.1.zip\n", "T5DR-Online-1.0.1.zip"), h)
        self.assertEqual(updater.parse_sums(f"{h.upper()} *T5DR-Online-1.0.1.zip", "T5DR-Online-1.0.1.zip"), h)
        self.assertIsNone(updater.parse_sums(f"{h}  other.zip\n", "T5DR-Online-1.0.1.zip"))
        self.assertIsNone(updater.parse_sums("garbage", "T5DR-Online-1.0.1.zip"))


class LobbyRelease(unittest.TestCase):
    """The public lobby's existing welcome is enough; no player login or game data is read."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        write(os.path.join(self.root, "lobby", "servers.json"), json.dumps({
            "format": "t5dr-servers/1", "servers": [
                {"name": "Public", "host": "public.example", "tls": "pin",
                 "fingerprint": "a" * 64, "default": True},
            ]}))

    def test_hello_uses_shipped_server_tls_and_closes_without_login(self):
        data, _ = release()
        from t5lobby.client import LobbyClient
        with mock.patch("t5lobby.client.LobbyClient", autospec=LobbyClient) as factory:
            client = factory.return_value
            client.connect.return_value = {"t": "welcome", "latest_release": data}
            self.assertEqual(updater.fetch_lobby_release(self.root), data)
        kwargs = factory.call_args.kwargs
        self.assertEqual(kwargs["server"], "public.example:7781")
        self.assertEqual(kwargs["tls_fingerprint"], "a" * 64)
        self.assertFalse(kwargs["tls"])
        self.assertEqual(kwargs["reconnect"], 0)
        self.assertEqual(kwargs["request_timeout"], updater.LOBBY_TIMEOUT)
        client.connect.assert_called_once_with(timeout=updater.LOBBY_TIMEOUT)
        client.close.assert_called_once_with()
        self.assertEqual([call[0] for call in client.method_calls], ["connect", "close"])

    def test_missing_field_and_unreachable_lobby_close_the_client(self):
        from t5lobby.client import LobbyClient
        with mock.patch("t5lobby.client.LobbyClient", autospec=LobbyClient) as factory:
            client = factory.return_value
            client.connect.return_value = {"t": "welcome"}       # an old server
            self.assertIsNone(updater.fetch_lobby_release(self.root))
            client.close.assert_called_once_with()
            client.reset_mock()
            client.connect.side_effect = OSError("unreachable")
            with self.assertRaises(OSError):
                updater.fetch_lobby_release(self.root)
            client.close.assert_called_once_with()

    def test_ca_certificate_validation_is_kept(self):
        write(os.path.join(self.root, "lobby", "servers.json"), json.dumps({
            "format": "t5dr-servers/1", "servers": [
                {"name": "Public", "host": "public.example", "tls": "ca"},
            ]}))
        with mock.patch("t5lobby.client.LobbyClient") as factory:
            factory.return_value.connect.return_value = {}
            updater.fetch_lobby_release(self.root)
        self.assertTrue(factory.call_args.kwargs["tls"])
        self.assertIsNone(factory.call_args.kwargs["tls_fingerprint"])

    def test_build_rejection_can_supply_metadata_without_admitting_a_login(self):
        from t5lobby.client import LobbyClient
        from t5lobby.proto import E_VERSION, LobbyError
        data, _ = release()
        for extra in ({"latest_release": data}, {"latest_release": None}, {}):
            with self.subTest(extra=extra):
                with mock.patch("t5lobby.client.LobbyClient", autospec=LobbyClient) as factory:
                    client = factory.return_value
                    client.connect.side_effect = LobbyError(E_VERSION, "build refused", **extra)
                    self.assertEqual(updater.fetch_lobby_release(self.root), extra.get("latest_release"))
                    self.assertEqual([call[0] for call in client.method_calls], ["connect", "close"])

    def test_other_lobby_errors_cannot_supply_release_metadata(self):
        from t5lobby.client import LobbyClient
        from t5lobby.proto import E_PROTO, LobbyError
        with mock.patch("t5lobby.client.LobbyClient", autospec=LobbyClient) as factory:
            client = factory.return_value
            error = LobbyError(E_PROTO, "protocol refused", latest_release=release()[0])
            client.connect.side_effect = error
            with self.assertRaises(LobbyError) as raised:
                updater.fetch_lobby_release(self.root)
            self.assertIs(raised.exception, error)
            client.close.assert_called_once_with()


class LobbyReleaseError(unittest.IsolatedAsyncioTestCase):
    async def test_build_rejection_preserves_only_the_optional_release_metadata(self):
        from t5lobby import proto
        from t5lobby.buildid import BuildInfo
        from t5lobby.client import LobbyClient
        data, _ = release()
        client = LobbyClient("public.example", BuildInfo("", ""))
        for code, fields, expected in (
                (proto.E_VERSION, {"latest_release": data}, {"latest_release": data}),
                (proto.E_VERSION, {"latest_release": None}, {"latest_release": None}),
                (proto.E_VERSION, {}, {}),
                (proto.E_VERSION, {"latest_release": "malformed"}, {}),
                (proto.E_PROTO, {"latest_release": data}, {})):
            with self.subTest(code=code, fields=fields):
                future = asyncio.get_running_loop().create_future()
                client._pending[1] = future
                await client._dispatch(dict(fields, t="error", re=1, code=code, msg="build refused",
                                            retry=2, unrelated="not retained"))
                with self.assertRaises(proto.LobbyError) as raised:
                    await future
                self.assertEqual(raised.exception.code, code)
                self.assertEqual(raised.exception.extra, dict(expected, retry=2))


class LobbyCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = os.path.join(self.tmp.name, updater.CACHE_FILE)
        self.data, _ = release("1.0.1", b"z", code_id="0123456789abcdef")
        # create=True also permits running this regression against the old updater: it will
        # ignore the lobby's available answer and hit GitHub, failing the lobby-first assertion.
        patch = mock.patch.object(updater, "fetch_lobby_release", return_value=self.data, create=True)
        self.lobby = patch.start()
        self.addCleanup(patch.stop)

    def test_lobby_first_without_any_github_api_request(self):
        gh = FakeGitHub(api_status=OSError("GitHub must not be needed"))
        rel, problem = updater.check_latest(self.cache, opener=gh, force=True)
        self.assertIsNone(problem)
        self.assertEqual(rel, updater.parse_release(self.data))
        self.assertEqual(rel["code_id"], "0123456789abcdef")
        self.assertEqual(rel["zip"]["sha256"], hashlib.sha256(b"z").hexdigest())
        self.lobby.assert_called_once_with()
        self.assertEqual(gh.calls, [])

    def test_lobby_is_asked_before_github_rate_limit_and_cache(self):
        write(self.cache, json.dumps({"fmt": updater.CACHE_FORMAT, "rate_reset": 5000,
                                     "checked": 1000, "release": None, "etag": 'W/"old"'}))
        before = tree(self.tmp.name)
        gh = FakeGitHub(api_status=429)
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1001, force=True)
        self.assertIsNone(problem)
        self.assertEqual(rel["version"], "1.0.1")
        self.assertEqual(gh.calls, [])
        self.assertEqual(tree(self.tmp.name), before)        # no lobby/GitHub cache mixing

    def test_github_when_lobby_has_nothing(self):
        self.lobby.return_value = None                      # old welcome or release --clear
        gh = FakeGitHub(api=self.data)
        rel, problem = updater.check_latest(self.cache, opener=gh)
        self.assertIsNone(problem)
        self.assertEqual(rel, updater.parse_release(self.data))
        self.assertEqual(len(gh.calls), 1)
        self.assertEqual(gh.calls[0][0], updater.API_LATEST)
        self.lobby.assert_called_once_with()

    def test_github_when_lobby_is_unreachable(self):
        self.lobby.side_effect = OSError("unreachable")
        gh = FakeGitHub(api=self.data)
        rel, problem = updater.check_latest(self.cache, opener=gh)
        self.assertIsNone(problem)
        self.assertEqual(rel, updater.parse_release(self.data))
        self.assertEqual(len(gh.calls), 1)
        self.lobby.assert_called_once_with()

    def test_unusable_lobby_metadata_falls_back_through_existing_rules(self):
        bad_url_assets = [dict(a) for a in self.data["assets"]]
        bad_url_assets[1]["browser_download_url"] = "https://evil.example/x.zip"
        for changes in ({"draft": True}, {"prerelease": True},
                        {"tag_name": "v1.0.1-rc1"}, {"assets": []},
                        {"assets": bad_url_assets}):
            with self.subTest(changes=changes):
                self.lobby.return_value = dict(self.data, **changes)
                gh = FakeGitHub(api=self.data)
                rel, problem = updater.check_latest(self.cache, opener=gh)
                self.assertIsNone(problem)
                self.assertEqual(rel, updater.parse_release(self.data))
                self.assertEqual(len(gh.calls), 1)

    def test_bad_signature_is_refused_from_lobby_and_github(self):
        data, files = release("1.0.1", b"zip must never be requested", sig=b"bad signature")
        for source in ("lobby", "github"):
            with self.subTest(source=source):
                self.lobby.return_value = data if source == "lobby" else None
                gh = FakeGitHub(files, api=data)
                rel, problem = updater.check_latest(self.cache, opener=gh, force=True)
                self.assertIsNone(problem)
                install = os.path.join(self.tmp.name, "install")
                os.makedirs(install, exist_ok=True)
                before = tree(install)
                with self.assertRaisesRegex(updater.UpdateError, "signature check"):
                    updater.prepare_update(rel, install, opener=gh, need_python=False)
                self.assertEqual(tree(install), before)
                self.assertNotIn(rel["zip"]["url"], [url for url, _ in gh.calls])
                for stage in updater.stage_roots(install):
                    self.assertFalse(os.path.exists(stage))

    def test_valid_signed_lobby_release_stages_with_the_existing_checks(self):
        seed = hashlib.sha256(b"updater lobby regression signing key").digest()
        data, files = release("1.0.1", make_zip(), sig=seed)
        self.lobby.return_value = data
        gh = FakeGitHub(files, api_status=OSError("GitHub API is unnecessary"))
        rel, problem = updater.check_latest(self.cache, opener=gh)
        self.assertIsNone(problem)
        install = os.path.join(self.tmp.name, "install")
        os.makedirs(install)
        with mock.patch.object(updater, "RELEASE_PUBLIC_KEYS", (release_sig.public_key(seed).hex(),)):
            staged = updater.prepare_update(rel, install, opener=gh, need_python=False)
        self.assertEqual(tree(staged["new"])["launcher/t5dr_launcher.pyw"], b"# new launcher\n")
        self.assertNotIn(updater.API_LATEST, [url for url, _ in gh.calls])

    def test_signed_sums_must_agree_with_metadata_digest_from_both_sources(self):
        seed = hashlib.sha256(b"updater lobby digest regression signing key").digest()
        data, files = release("1.0.1", b"zip must never be requested", sig=seed, api_digest="0" * 64)
        for source in ("lobby", "github"):
            with self.subTest(source=source):
                self.lobby.return_value = data if source == "lobby" else None
                gh = FakeGitHub(files, api=data)
                rel, problem = updater.check_latest(self.cache, opener=gh, force=True)
                self.assertIsNone(problem)
                install = os.path.join(self.tmp.name, "install")
                os.makedirs(install, exist_ok=True)
                with mock.patch.object(updater, "RELEASE_PUBLIC_KEYS", (release_sig.public_key(seed).hex(),)):
                    with self.assertRaisesRegex(updater.UpdateError, "GitHub disagree"):
                        updater.prepare_update(rel, install, opener=gh, need_python=False)
                self.assertEqual(tree(install), {})
                self.assertNotIn(rel["zip"]["url"], [url for url, _ in gh.calls])
                for stage in updater.stage_roots(install):
                    self.assertFalse(os.path.exists(stage))


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = os.path.join(self.tmp.name, updater.CACHE_FILE)
        self.data, _ = release("1.0.1", b"z")
        patch = mock.patch.object(updater, "fetch_lobby_release", return_value=None, create=True)
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_start_asks_conditionally(self):
        # 1.1.7: every start asks GitHub (1.1.4's launchers reused an hour-old answer and kept offering the
        # withdrawn 1.1.5 after 1.1.6 was out) -- with the cached ETag and Last-Modified, so an unchanged release
        # is a 304, which does not use up the 60 requests an hour
        gh = FakeGitHub(api=self.data, api_headers={"ETag": 'W/"1"', "Last-Modified": "Tue, 27 Oct 2026 16:50:00 GMT"})
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1000)
        self.assertEqual((rel["version"], problem), ("1.0.1", None))
        self.assertNotIn("If-None-Match", gh.calls[0][1])
        gh.api_status = 304
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1000 + 60)      # the next start, a minute on
        self.assertEqual((rel["version"], problem), ("1.0.1", None))
        self.assertEqual(len(gh.calls), 2)
        self.assertEqual(gh.calls[1][0], updater.API_LATEST)
        self.assertEqual(gh.calls[1][1].get("If-None-Match"), 'W/"1"')
        self.assertEqual(gh.calls[1][1].get("If-Modified-Since"), "Tue, 27 Oct 2026 16:50:00 GMT")

    def test_a_new_release_is_seen_at_the_next_start(self):
        gh = FakeGitHub(api=self.data)
        self.assertEqual(updater.check_latest(self.cache, opener=gh, now=1000)[0]["version"], "1.0.1")
        gh.api, _ = release("1.0.2", b"y")                                              # published meanwhile
        gh.api_headers = {"ETag": 'W/"2"'}
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1000 + 60)
        self.assertEqual((rel["version"], problem), ("1.0.2", None))

    def test_a_cache_with_unreflowed_notes_is_asked_again(self):
        # (1.1.6 and older parsed the notes with their hard line breaks: a 304 would keep showing them)
        rel = updater.parse_release(self.data)
        with open(self.cache, "w", encoding="utf-8") as f:
            json.dump({"fmt": 2, "checked": 1000, "etag": 'W/"1"', "release": rel}, f)
        gh = FakeGitHub(api=self.data)
        updater.check_latest(self.cache, opener=gh, now=1001)
        self.assertNotIn("If-None-Match", gh.calls[0][1])                       # unconditional: a fresh 200

    def test_max_age_reuses_a_young_answer(self):
        gh = FakeGitHub(api=self.data)
        updater.check_latest(self.cache, opener=gh, now=1000)
        rel, _ = updater.check_latest(self.cache, opener=gh, now=1000 + 30, max_age=60)
        self.assertEqual((rel["version"], len(gh.calls)), ("1.0.1", 1))

    def test_button_forces_a_new_check(self):
        gh = FakeGitHub(api=self.data)
        updater.check_latest(self.cache, opener=gh, now=1000)
        updater.check_latest(self.cache, opener=gh, now=1001, force=True)
        self.assertEqual(len(gh.calls), 2)

    def test_quiet_failures(self):
        for err in (urllib.error.URLError("no network"), OSError("down"), TimeoutError(), 500):
            gh = FakeGitHub(api=self.data, api_status=err)
            rel, problem = updater.check_latest(self.cache, opener=gh, now=1000, force=True)
            self.assertIsNone(rel)
            self.assertTrue(problem)
        gh = FakeGitHub(api={"not": "a release"})
        self.assertEqual(updater.check_latest(self.cache, opener=gh, now=1000, force=True)[0], None)

    def test_no_release_yet(self):
        gh = FakeGitHub(api_status=404)
        self.assertEqual(updater.check_latest(self.cache, opener=gh, now=1000), (None, None))

    def test_rate_limit_is_remembered(self):
        gh = FakeGitHub(api=self.data, api_status=403, api_headers={"X-RateLimit-Remaining": "0",
                                                                     "X-RateLimit-Reset": "5000"})
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1000)
        self.assertIsNone(rel)
        self.assertTrue(problem)
        gh.api_status = 200
        rel, problem = updater.check_latest(self.cache, opener=gh, now=2000)   # at start: quiet
        self.assertEqual((rel, problem), (None, None))
        rel, problem = updater.check_latest(self.cache, opener=gh, now=2000, force=True)
        self.assertIn("wait", problem)
        self.assertEqual(len(gh.calls), 1)
        rel, problem = updater.check_latest(self.cache, opener=gh, now=5001)
        self.assertEqual(rel["version"], "1.0.1")

    def test_rate_limited_start_uses_only_a_young_answer(self):
        gh = FakeGitHub(api=self.data)
        updater.check_latest(self.cache, opener=gh, now=1000)
        gh.api_status, gh.api_headers = 403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "20000"}
        self.assertEqual(updater.check_latest(self.cache, opener=gh, now=1100)[1],
                         "GitHub limits update checks right now. Try again later.")
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1200)            # limited, answer 200 s old
        self.assertEqual((rel["version"], problem), ("1.0.1", None))
        rel, problem = updater.check_latest(self.cache, opener=gh, now=1000 + updater.CHECK_INTERVAL + 1)
        self.assertEqual((rel, problem), (None, None))                                  # too old to stand in
        self.assertEqual(len(gh.calls), 2)


# --------------------------------------------------------------------------- download, check, unpack

class DownloadRetry(unittest.TestCase):
    """Retry network failures without installing partial bytes or ignoring cancel."""

    URL = "https://github.com/TheWishin/T5DROnline/releases/download/v1.0.1/T5DR-Online-1.0.1.zip"

    def setUp(self):
        scratch = os.path.join(ROOT, "build")
        os.makedirs(scratch, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch, prefix="updater-retry-")
        self.addCleanup(self.tmp.cleanup)
        self.dest = os.path.join(self.tmp.name, "download.zip")
        self.body = b"complete release bytes"
        self.wait_patch = mock.patch.object(updater, "wait_download_retry")
        self.wait = self.wait_patch.start()
        self.addCleanup(self.wait_patch.stop)

    def timeout(self):
        # errno is sufficient on every platform; Windows may instead expose winerror.
        return urllib.error.URLError(OSError(10060, "connection attempt timed out"))

    def test_winerror_10060_once_then_success_preserves_progress(self):
        calls, progress = [], []

        def opener(*args, **kwargs):
            calls.append(args[0])
            if len(calls) == 1:
                raise self.timeout()
            return FakeResponse(self.body, {"Content-Length": str(len(self.body))})

        digest = updater.download(self.URL, self.dest, opener=opener,
                                  expect_size=len(self.body), progress=lambda *p: progress.append(p))
        self.assertEqual(calls, [self.URL, self.URL])
        self.wait.assert_called_once_with(2, None)
        self.assertEqual(digest, hashlib.sha256(self.body).hexdigest())
        self.assertEqual(tree(self.tmp.name), {"download.zip": self.body})
        self.assertEqual(progress[-1], (len(self.body), len(self.body)))

    def test_winerror_10060_gives_up_after_three_attempts_with_guidance(self):
        opener = mock.Mock(side_effect=self.timeout())
        # Existing installed bytes must survive even when a destination is present.
        write(self.dest, b"installed launcher")
        with self.assertRaises(updater.UpdateError) as caught:
            updater.download(self.URL, self.dest, opener=opener)
        self.assertEqual(opener.call_count, 3)
        self.assertEqual(self.wait.call_args_list, [mock.call(2, None), mock.call(5, None)])
        message = str(caught.exception).lower()
        for phrase in ("timed out", "not damaged", "connection", "vpn", "firewall", "press 'try again'"):
            self.assertIn(phrase, message)
        self.assertEqual(tree(self.tmp.name), {"download.zip": b"installed launcher"})

    def test_404_is_not_retried(self):
        error = urllib.error.HTTPError(self.URL, 404, "not found", {}, io.BytesIO())
        opener = mock.Mock(side_effect=error)
        with self.assertRaises(urllib.error.HTTPError):
            updater.download(self.URL, self.dest, opener=opener)
        self.assertEqual(opener.call_count, 1)
        self.wait.assert_not_called()
        self.assertEqual(tree(self.tmp.name), {})

    def test_transient_error_variants_are_retried(self):
        winerror = OSError("Windows connection timed out")
        winerror.winerror = 10060
        for error in (socket.timeout("timed out"), TimeoutError(), ConnectionResetError(),
                      OSError(10054, "reset"), OSError(10053, "aborted"), winerror,
                      urllib.error.URLError(ConnectionResetError())):
            with self.subTest(error=repr(error)):
                self.wait.reset_mock()
                opener = mock.Mock(side_effect=[error, FakeResponse(self.body)])
                updater.download(self.URL, self.dest, opener=opener)
                self.assertEqual(opener.call_count, 2)
                self.wait.assert_called_once_with(2, None)

    def test_clean_short_read_once_then_success(self):
        for expect_size, headers in ((None, {"Content-Length": str(len(self.body))}),
                                     (len(self.body), {})):
            with self.subTest(expect_size=expect_size):
                self.wait.reset_mock()
                opener = mock.Mock(side_effect=[FakeResponse(self.body[:4], headers),
                                                FakeResponse(self.body, headers)])
                digest = updater.download(self.URL, self.dest, opener=opener,
                                          expect_size=expect_size)
                self.assertEqual(opener.call_count, 2)
                self.wait.assert_called_once_with(2, None)
                self.assertEqual(digest, hashlib.sha256(self.body).hexdigest())
                self.assertEqual(tree(self.tmp.name), {"download.zip": self.body})

    def test_clean_short_reads_give_up_without_replacing_installed_launcher(self):
        for expect_size, headers in ((None, {"Content-Length": str(len(self.body))}),
                                     (len(self.body), {})):
            with self.subTest(expect_size=expect_size):
                self.wait.reset_mock()
                write(self.dest, b"installed launcher")
                opener = mock.Mock(side_effect=lambda *a, **k: FakeResponse(self.body[:4], headers))
                with self.assertRaises(updater.UpdateError):
                    updater.download(self.URL, self.dest, opener=opener, expect_size=expect_size)
                self.assertEqual(opener.call_count, 3)
                self.assertEqual(self.wait.call_args_list, [mock.call(2, None), mock.call(5, None)])
                self.assertEqual(tree(self.tmp.name), {"download.zip": b"installed launcher"})

    def test_excess_expected_size_is_not_retried(self):
        opener = mock.Mock(return_value=FakeResponse(self.body))
        write(self.dest, b"installed launcher")
        with self.assertRaises(updater.UpdateError) as caught:
            updater.download(self.URL, self.dest, opener=opener, expect_size=len(self.body) - 1)
        message = str(caught.exception)
        self.assertIn("bigger", message)
        self.assertNotIn("stopped early", message)
        self.assertNotIn("timed out", message)
        self.assertEqual(opener.call_count, 1)
        self.wait.assert_not_called()
        self.assertEqual(tree(self.tmp.name), {"download.zip": b"installed launcher"})

    def test_oversized_downloads_are_not_retried_or_reported_as_short(self):
        for headers, limits in (({}, {"max_bytes": 2}),
                                ({"Content-Length": str(len(self.body))}, {"max_bytes": 2}),
                                ({"Content-Length": "2"}, {})):
            with self.subTest(headers=headers, limits=limits):
                opener = mock.Mock(return_value=FakeResponse(self.body, headers))
                write(self.dest, b"installed launcher")
                with self.assertRaises(updater.UpdateError) as caught:
                    updater.download(self.URL, self.dest, opener=opener, **limits)
                message = str(caught.exception)
                self.assertIn("bigger", message)
                self.assertNotIn("stopped early", message)
                self.assertNotIn("timed out", message)
                self.assertEqual(opener.call_count, 1)
                self.wait.assert_not_called()
                self.assertEqual(tree(self.tmp.name), {"download.zip": b"installed launcher"})

    def test_retry_feedback_precedes_each_wait(self):
        events = []
        self.wait.side_effect = lambda delay, cancel: events.append(("wait", delay))
        opener = mock.Mock(side_effect=self.timeout())
        with self.assertRaises(updater.UpdateError):
            updater.download(self.URL, self.dest, opener=opener,
                             retry=lambda: events.append(("retry",)))
        self.assertEqual(events, [("retry",), ("wait", 2), ("retry",), ("wait", 5)])
        self.assertEqual(opener.call_count, 3)
        self.assertEqual(tree(self.tmp.name), {})

    def test_retry_feedback_keeps_displayed_progress(self):
        up = object.__new__(updater.Updater)
        up.win = object()
        up.progress = {"value": 350}
        up.msg = mock.Mock()
        up._progress("retry", 0, 0)
        up.msg.set.assert_called_once_with("Connection problem, trying again...")
        self.assertEqual(up.progress["value"], 350)

    def test_progress_never_decreases_across_retry(self):
        class Chunked(FakeResponse):
            def read(response, size=-1):
                return super(Chunked, response).read(min(size, 3))

        headers = {"Content-Length": str(len(self.body))}
        opener = mock.Mock(side_effect=[FakeResponse(self.body[:8], headers),
                                        Chunked(self.body, headers)])
        progress = []
        updater.download(self.URL, self.dest, opener=opener,
                         progress=lambda n, total: progress.append((n, total)))
        self.assertEqual(opener.call_count, 2)
        self.wait.assert_called_once_with(2, None)
        self.assertEqual(progress[0], (8, len(self.body)))
        self.assertEqual(progress[-1], (len(self.body), len(self.body)))
        self.assertEqual([n for n, _ in progress], sorted(n for n, _ in progress))
        self.assertTrue(all(total == len(self.body) for _, total in progress))

    def test_partial_attempt_restarts_with_fresh_bytes_and_hash(self):
        class Interrupted(FakeResponse):
            def read(response, size=-1):
                if response.tell():
                    raise self.timeout()
                return super(Interrupted, response).read(4)

        opener = mock.Mock(side_effect=[Interrupted(b"bad first bytes"), FakeResponse(self.body)])
        digest = updater.download(self.URL, self.dest, opener=opener)
        self.assertEqual(opener.call_count, 2)
        self.assertEqual(digest, hashlib.sha256(self.body).hexdigest())
        self.assertEqual(tree(self.tmp.name), {"download.zip": self.body})

    def test_partial_failures_leave_install_and_staging_unchanged(self):
        install = os.path.join(self.tmp.name, "install")
        make_install(install)
        before = tree(install)
        data, files = release("1.0.1", make_zip())
        gh = FakeGitHub(files)
        attempts = []

        class Interrupted(FakeResponse):
            def read(response, size=-1):
                if response.tell():
                    raise self.timeout()
                return super(Interrupted, response).read(4)

        def opener(url, *args, **kwargs):
            if url == self.URL:
                attempts.append(url)
                return Interrupted(files[url])
            return gh(url, *args, **kwargs)

        with mock.patch.object(updater, "RELEASE_PUBLIC_KEYS", ()):
            with self.assertRaisesRegex(updater.UpdateError, "timed out"):
                updater.prepare_update(updater.parse_release(data), install, opener=opener)
        self.assertEqual(len(attempts), 3)
        self.assertEqual(tree(install), before)
        for stage in updater.stage_roots(install):
            self.assertFalse(os.path.exists(stage), stage)

    def test_cancel_before_open_never_connects(self):
        cancel = threading.Event()
        cancel.set()
        opener = mock.Mock(side_effect=AssertionError("connected after cancel"))
        with self.assertRaises(updater.Cancelled):
            updater.download(self.URL, self.dest, opener=opener, cancel=cancel)
        opener.assert_not_called()
        self.assertEqual(tree(self.tmp.name), {})

    def test_cancel_during_retry_wait_does_not_open_again(self):
        self.wait_patch.stop()  # Exercise the real cancellation-aware wait without sleeping.
        cancel = mock.Mock()
        cancel.is_set.return_value = False
        cancel.wait.return_value = True
        opener = mock.Mock(side_effect=self.timeout())
        with self.assertRaises(updater.Cancelled):
            updater.download(self.URL, self.dest, opener=opener, cancel=cancel)
        self.assertEqual(opener.call_count, 1)
        cancel.wait.assert_called_once_with(2)
        self.assertEqual(tree(self.tmp.name), {})

    def test_progress_can_cancel_without_publishing_download(self):
        cancel = threading.Event()
        opener = mock.Mock(return_value=FakeResponse(self.body))
        with self.assertRaises(updater.Cancelled):
            updater.download(self.URL, self.dest, opener=opener, cancel=cancel,
                             progress=lambda *_: cancel.set())
        self.assertEqual(opener.call_count, 1)
        self.wait.assert_not_called()
        self.assertEqual(tree(self.tmp.name), {})

    def test_validation_failures_are_not_retried(self):
        for error in (updater.UpdateError("refused redirect"), OSError(13, "permission denied")):
            with self.subTest(error=repr(error)):
                opener = mock.Mock(side_effect=error)
                with self.assertRaises(type(error)):
                    updater.download(self.URL, self.dest, opener=opener)
                self.assertEqual(opener.call_count, 1)
        opener = mock.Mock(return_value=FakeResponse(self.body))
        with self.assertRaises(updater.UpdateError):
            updater.download(self.URL, self.dest, opener=opener, max_bytes=2)
        self.assertEqual(opener.call_count, 1)
        self.wait.assert_not_called()
        self.assertEqual(tree(self.tmp.name), {})


class Prepare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.install = os.path.join(self.tmp.name, "T5DR-Online-1.0.0")
        make_install(self.install)
        self.before = tree(self.install)
        # The shipped launcher has the owner's key, so every release here is signed (with a throwaway key
        # of this test): the checks below must be reached, not stopped early by "not signed".
        self.seed = os.urandom(32)
        p = mock.patch.object(updater, "RELEASE_PUBLIC_KEYS", (release_sig.public_key(self.seed).hex(),))
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def prepare(self, data, files):
        if not any(a["name"] == "SHA256SUMS.sig" for a in data["assets"]):
            sums_url = data["assets"][0]["browser_download_url"]
            sig = release_sig.make_sig_file(self.seed, data["tag_name"][1:], files[sums_url]).encode()
            url = sums_url + ".sig"
            data["assets"].append({"name": "SHA256SUMS.sig", "size": len(sig), "state": "uploaded",
                                   "browser_download_url": url})
            files[url] = sig
        rel = updater.parse_release(data)
        try:
            return updater.prepare_update(rel, self.install, opener=FakeGitHub(files))
        except updater.UpdateError as e:
            self.assertNotIn("signature", str(e))        # refused for the reason the test is about
            self.assertNotIn("not signed", str(e))
            raise

    def assert_nothing_changed(self):
        self.assertEqual(tree(self.install), self.before)
        for d in updater.stage_roots(self.install):
            self.assertFalse(os.path.exists(d), d)

    def test_good_update_is_staged_next_to_the_install(self):
        z = make_zip("1.0.1")
        staged = self.prepare(*release("1.0.1", z))
        self.assertEqual(staged["sroot"], self.install + ".update")
        self.assertEqual(tree(staged["new"])["launcher/t5dr_launcher.pyw"], b"# new launcher\n")
        self.assertTrue(os.path.exists(os.path.join(staged["sroot"], "runner", "python", "pythonw.exe")))
        self.assertTrue(os.path.exists(os.path.join(staged["sroot"], "runner", "t5dr_update.py")))
        self.assertFalse(os.path.exists(os.path.join(staged["sroot"], "download", "T5DR-Online-1.0.1.zip")))
        self.assertEqual(tree(self.install), self.before)

    def test_retry_wait_is_reported_for_each_download(self):
        data, files = release("1.0.1", make_zip(), sig=self.seed)
        for failed_url in files:
            with self.subTest(url=failed_url):
                gh = FakeGitHub(files)
                stages, waits = [], []
                failed = False

                def opener(url, *args, **kwargs):
                    nonlocal failed
                    if url == failed_url and not failed:
                        failed = True
                        raise TimeoutError()
                    return gh(url, *args, **kwargs)

                def wait(delay, cancel):
                    self.assertEqual(stages[-1], ("retry", 0, 0))
                    waits.append(delay)

                with mock.patch.object(updater, "wait_download_retry", side_effect=wait):
                    staged = updater.prepare_update(updater.parse_release(data), self.install, opener=opener,
                                                    progress=lambda *args: stages.append(args))
                self.assertEqual(waits, [2])
                self.assertEqual(stages.count(("retry", 0, 0)), 1)
                self.assertEqual(tree(self.install), self.before)
                shutil.rmtree(staged["sroot"])

    def test_checksum_mismatch_is_refused(self):
        z = make_zip("1.0.1")
        data, files = release("1.0.1", z, api_digest=None)
        url = data["assets"][1]["browser_download_url"]
        files[url] = z[:-1] + bytes([z[-1] ^ 1])                  # one bit flipped on the way
        with self.assertRaisesRegex(updater.UpdateError, "SHA-256"):
            self.prepare(data, files)
        self.assert_nothing_changed()

    def test_sums_disagree_with_github(self):
        z = make_zip("1.0.1")
        with self.assertRaisesRegex(updater.UpdateError, "disagree"):
            self.prepare(*release("1.0.1", z, api_digest="00" * 32))
        self.assert_nothing_changed()

    def test_sums_without_the_zip(self):
        z = make_zip("1.0.1")
        with self.assertRaisesRegex(updater.UpdateError, "no line"):
            self.prepare(*release("1.0.1", z, sums=("ab" * 32) + "  T5DR-Online-1.0.0.zip\n"))
        self.assert_nothing_changed()

    def test_short_download(self):
        z = make_zip("1.0.1")
        data, files = release("1.0.1", z)
        files[data["assets"][1]["browser_download_url"]] = z[:1000]
        with mock.patch.object(updater, "wait_download_retry") as wait, self.assertRaises(updater.UpdateError):
            self.prepare(data, files)
        self.assertEqual(wait.call_args_list, [mock.call(2, None), mock.call(5, None)])
        self.assert_nothing_changed()

    def test_bad_archives(self):
        cases = {
            "zip slip": make_zip("1.0.1", {"T5DR-Online-1.0.1/../../evil.py": "x"}),
            "absolute": make_zip("1.0.1", {"/evil.py": "x"}),
            "backslash": make_zip("1.0.1", {"T5DR-Online-1.0.1/..\\..\\evil.py": "x"}),
            "drive": make_zip("1.0.1", {"C:/evil.py": "x"}),
            "second top folder": make_zip("1.0.1", {"Other/evil.py": "x"}),
            "player's native folder": make_zip("1.0.1", {"T5DR-Online-1.0.1/native/gamedata/x": "x"}),
            "player's settings": make_zip("1.0.1", {"T5DR-Online-1.0.1/launcher.json": "{}"}),
            "wrong version inside": make_zip("1.0.1", inner_version="1.0.9"),
            "wrong top folder": make_zip("1.0.1", top="T5DR-Online-1.0.2"),
            "native with a trailing dot": make_zip("1.0.1", {"T5DR-Online-1.0.1/native./gamedata/x": "x"}),
            "settings with a trailing space": make_zip("1.0.1", {"T5DR-Online-1.0.1/launcher.json ": "{}"}),
            "a device name": make_zip("1.0.1", {"T5DR-Online-1.0.1/tools/CON": "x"}),
            "a device name with an extension": make_zip("1.0.1", {"T5DR-Online-1.0.1/tools/nul.txt": "x"}),
        }
        for why, z in cases.items():
            with self.subTest(why):
                with self.assertRaises(updater.UpdateError):
                    self.prepare(*release("1.0.1", z))
                self.assert_nothing_changed()
                self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "evil.py")))


# --------------------------------------------------------------------------- the release signature

class Signature(unittest.TestCase):
    """SHA256SUMS signed with the owner's Ed25519 key (launcher/release_sig.py): once the launcher has a
    key, a release without a valid signature by it is refused -- the case of a stolen release token or
    a hijacked GitHub login, where zip, SHA256SUMS and GitHub's digest all agree."""

    RFC8032 = [   # RFC 8032 section 7.1, tests 1-3: (secret key, public key, message, signature)
        ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
         "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
         "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f05"
         "95bbe24655141438e7a100b"),
        ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
         "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
         "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eae"
         "b4302aeeb00d291612bb0c00"),
        ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
         "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", "af82",
         "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e97"
         "16ed28dc027beceea1ec40a"),
    ]

    def setUp(self):
        patch = mock.patch.object(updater, "fetch_lobby_release", return_value=None, create=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.install = os.path.join(self.tmp.name, "T5DR-Online-1.0.0")
        make_install(self.install)
        self.before = tree(self.install)
        self.seed = os.urandom(32)                       # a throwaway key made for this test only
        self.pub = release_sig.public_key(self.seed).hex()
        p = mock.patch.object(updater, "RELEASE_PUBLIC_KEYS", (self.pub,))
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def prepare(self, data, files):
        return updater.prepare_update(updater.parse_release(data), self.install, opener=FakeGitHub(files))

    def refused(self, data, files, why):
        with self.assertRaisesRegex(updater.UpdateError, why):
            self.prepare(data, files)
        self.assertEqual(tree(self.install), self.before)
        for d in updater.stage_roots(self.install):
            self.assertFalse(os.path.exists(d), d)

    def sig_of(self, rel):
        data, files = rel
        return files[data["assets"][-1]["browser_download_url"]]

    def test_rfc8032_vectors(self):
        for sk, pk, msg, sig in self.RFC8032:
            sk, msg, sig = bytes.fromhex(sk), bytes.fromhex(msg), bytes.fromhex(sig)
            self.assertEqual(release_sig.public_key(sk).hex(), pk)
            self.assertEqual(release_sig.sign(sk, msg), sig)
            self.assertTrue(release_sig.verify(bytes.fromhex(pk), msg, sig))
            self.assertFalse(release_sig.verify(bytes.fromhex(pk), msg + b"x", sig))
            for i in (0, 31, 32, 63):
                bad = bytearray(sig)
                bad[i] ^= 0x01
                self.assertFalse(release_sig.verify(bytes.fromhex(pk), msg, bytes(bad)), i)

    def test_malleable_and_broken_signatures(self):
        sk, pk, msg, sig = (bytes.fromhex(x) for x in self.RFC8032[1])
        s = int.from_bytes(sig[32:], "little") + release_sig._L          # S + L: the same point, refused
        self.assertFalse(release_sig.verify(pk, msg, sig[:32] + s.to_bytes(32, "little")))
        self.assertFalse(release_sig.verify(pk, msg, sig[:63]))
        self.assertFalse(release_sig.verify(bytes([0xFF] * 32), msg, sig))      # not a point
        self.assertFalse(release_sig.verify(pk[:31], msg, sig))

    def test_same_as_pycryptodome(self):
        try:
            from Crypto.PublicKey import ECC
            from Crypto.Signature import eddsa
        except ImportError:
            self.skipTest("pycryptodome with EdDSA is not installed")
        for n in range(8):
            seed, msg = os.urandom(32), os.urandom(n * 13)
            key = ECC.construct(curve="Ed25519", seed=seed)
            sig = eddsa.new(key, "rfc8032").sign(msg)
            self.assertEqual(release_sig.sign(seed, msg), sig)
            self.assertEqual(release_sig.public_key(seed), key.public_key().export_key(format="raw"))

    def test_signed_release_installs(self):
        z = make_zip("1.0.1")
        staged = self.prepare(*release("1.0.1", z, sig=self.seed))
        self.assertEqual(tree(staged["new"])["launcher/t5dr_launcher.pyw"], b"# new launcher\n")

    def test_unsigned_release_is_refused(self):
        self.refused(*release("1.0.1", make_zip("1.0.1")), "not signed")

    def test_release_by_another_key_is_refused(self):
        self.refused(*release("1.0.1", make_zip("1.0.1"), sig=os.urandom(32)), "does not know")

    def test_a_forged_key_id_does_not_help(self):
        data, files = release("1.0.1", make_zip("1.0.1"), sig=os.urandom(32))
        url = data["assets"][-1]["browser_download_url"]
        doc = json.loads(files[url])
        doc["key"] = release_sig.key_id(bytes.fromhex(self.pub))           # claims the owner's key
        files[url] = json.dumps(doc).encode()
        self.refused(data, files, "does not match")

    def test_replaced_zip_and_sums_with_the_old_signature(self):
        """A compromised release: a new zip with matching SHA256SUMS and GitHub digest, the genuine .sig."""
        good = release("1.0.1", make_zip("1.0.1"), sig=self.seed)
        evil = make_zip("1.0.1", {"T5DR-Online-1.0.1/tools/evil.py": "x"})
        self.refused(*release("1.0.1", evil, sig=self.sig_of(good)), "does not match")

    def test_an_old_signed_release_cannot_pose_as_a_new_one(self):
        """Downgrade: 1.0.1's genuine zip, SHA256SUMS and signature re-published as 1.0.2."""
        z = make_zip("1.0.1")
        old = release("1.0.1", z, sig=self.seed)
        sums = old[1][old[0]["assets"][0]["browser_download_url"]].decode()
        self.refused(*release("1.0.2", z, sums=sums, sig=self.sig_of(old)), "not 1.0.2")

    def test_garbage_signature_files(self):
        z = make_zip("1.0.1")
        kid = release_sig.key_id(bytes.fromhex(self.pub))
        for junk in (b"", b"{", b"[]", b'{"format": "x"}', bytes([0xFF, 0xFE]) * 10, b"[" * 3000,
                     json.dumps({"format": release_sig.FORMAT, "version": "1.0.1", "key": kid,
                                 "signature": "zz"}).encode()):
            with self.subTest(junk=junk[:20]):
                self.refused(*release("1.0.1", z, sig=junk), "signature")

    def test_oversized_signature_file(self):
        self.refused(*release("1.0.1", make_zip("1.0.1"), sig=b" " * (updater.MAX_SIG + 10)), "bigger")

    def test_no_key_configured_keeps_the_old_check(self):
        with mock.patch.object(updater, "RELEASE_PUBLIC_KEYS", ()):
            self.assertTrue(self.prepare(*release("1.0.1", make_zip("1.0.1")))["new"])

    def test_shipped_public_keys_are_keys(self):
        import ast
        with open(os.path.join(ROOT, "launcher", "updater.py"), encoding="utf-8") as f:
            src = f.read()
        node = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign)
                    and any(getattr(t, "id", None) == "RELEASE_PUBLIC_KEYS" for t in n.targets))
        for k in ast.literal_eval(node.value):
            release_sig.parse_public_key(k)                  # 64 hex digits and a point on the curve

    def test_test_versions_are_never_installed(self):
        for change in (lambda d: d.update(prerelease=True),
                       lambda d: d.update(tag_name="v1.0.1-rc1"),
                       lambda d: d.update(tag_name="v1.0.1+build5")):
            data, _ = release("1.0.1", b"z")
            change(data)
            with self.assertRaisesRegex(updater.UpdateError, "test version"):
                updater.parse_release(data)

    def test_old_cache_is_asked_again(self):
        cache = os.path.join(self.tmp.name, updater.CACHE_FILE)
        data, _ = release("1.0.1", b"z")
        old = updater.parse_release(data)
        old.pop("sig")
        write(cache, json.dumps({"checked": 1000, "etag": 'W/"1"', "release": old}))
        gh = FakeGitHub(api=data)
        updater.check_latest(cache, opener=gh, now=1001)
        self.assertEqual(len(gh.calls), 1)                         # not answered from the old cache
        self.assertNotIn("If-None-Match", gh.calls[0][1])

    def test_swap_step_runs_isolated(self):
        with mock.patch.object(updater, "_spawn") as spawn:
            updater.start_swap({"sroot": self.tmp.name, "new": self.tmp.name}, "1.0.0", "1.0.1", root=self.install,
                               wait_pid=0, python="py.exe")
        self.assertEqual(spawn.call_args[0][0][:3], ["py.exe", "-I", "-B"])


class ShippedKey(unittest.TestCase):
    """The key list as shipped (no mock): the owner's public key is in, so an update that is not signed
    by it is refused and nothing changes. (Only the public key is used; the private key is not in the
    repository, so a release signed by the owner is checked by hand: docs/RELEASING.md, step 6.)"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.install = os.path.join(self.tmp.name, "T5DR-Online-1.0.0")
        make_install(self.install)
        self.before = tree(self.install)

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, data, files, why):
        with self.assertRaisesRegex(updater.UpdateError, why):
            updater.prepare_update(updater.parse_release(data), self.install, opener=FakeGitHub(files))
        self.assertEqual(tree(self.install), self.before)
        for d in updater.stage_roots(self.install):
            self.assertFalse(os.path.exists(d), d)

    def test_a_key_is_shipped(self):
        self.assertGreaterEqual(len(updater.RELEASE_PUBLIC_KEYS), 1)
        for k in updater.RELEASE_PUBLIC_KEYS:
            release_sig.parse_public_key(k)

    def test_unsigned_release_is_refused(self):
        self.refused(*release("1.0.1", make_zip("1.0.1")), "not signed")

    def test_release_signed_by_another_key_is_refused(self):
        self.refused(*release("1.0.1", make_zip("1.0.1"), sig=os.urandom(32)), "does not know")

    def test_wrong_signature_under_the_owners_key_id_is_refused(self):
        data, files = release("1.0.1", make_zip("1.0.1"), sig=os.urandom(32))
        url = data["assets"][-1]["browser_download_url"]
        doc = json.loads(files[url])
        doc["key"] = release_sig.key_id(bytes.fromhex(updater.RELEASE_PUBLIC_KEYS[0]))
        files[url] = json.dumps(doc).encode()
        self.refused(data, files, "does not match")


# --------------------------------------------------------------------------- the swap

class Swap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.install = os.path.join(self.tmp.name, "T5DR Online Ł東京")      # any folder name
        self.new = os.path.join(self.tmp.name, "stage", "new", "T5DR-Online-1.0.1")
        self.backup = os.path.join(self.tmp.name, "stage", "backup")
        make_install(self.install)
        make_new(self.new)
        self.before = tree(self.install)
        self.new_before = tree(self.new)

    def tearDown(self):
        self.tmp.cleanup()

    def player_files(self, t):
        return {k: v for k, v in t.items() if k.startswith("native/") or k in (
            "launcher.json", "launcher.log", "my game.pkg")}

    def test_swap_keeps_native_and_settings(self):
        mtime = os.path.getmtime(os.path.join(self.install, "native", "logs", "game-20261018-120000.log"))
        journal = updater.swap(self.install, self.new, self.backup, "1.0.1")
        after = tree(self.install)
        self.assertEqual(self.player_files(after), self.player_files(self.before))
        self.assertEqual(os.path.getmtime(os.path.join(self.install, "native", "logs",
                                                       "game-20261018-120000.log")), mtime)
        for rel, data in self.new_before.items():
            self.assertEqual(after[rel], data, rel)
        self.assertNotIn("tools/old_only.py", after)                 # a file the new release dropped
        self.assertEqual(tree(self.backup)["tools/old_only.py"], self.before["tools/old_only.py"])
        self.assertIn("lobby", journal["new"])
        self.assertNotIn("native", journal["old"] + journal["new"])
        self.assertEqual(updater.local_version(self.install), "1.0.1")

    def test_failed_move_rolls_back(self):
        calls = {"n": 0}

        def flaky(src, dst):
            if os.path.dirname(src) == self.new:
                calls["n"] += 1
                if calls["n"] == 4:
                    raise PermissionError(13, "in use (antivirus)", src)
            os.rename(src, dst)
        with self.assertRaises(updater.SwapFailed) as cm:
            updater.swap(self.install, self.new, self.backup, "1.0.1", move=flaky)
        self.assertEqual(cm.exception.problems, [])
        self.assertEqual(tree(self.install), self.before)            # exactly as before
        self.assertEqual(tree(self.new), self.new_before)            # the staged release is intact again

    def test_bad_new_release_rolls_back(self):
        write(os.path.join(self.new, "release.json"), json.dumps({"version": "1.0.9"}))
        with self.assertRaisesRegex(updater.SwapFailed, "release.json"):
            updater.swap(self.install, self.new, self.backup, "1.0.1")
        self.assertEqual(tree(self.install), self.before)

    def test_missing_python_rolls_back(self):
        os.remove(os.path.join(self.new, "python", "pythonw.exe"))
        with self.assertRaisesRegex(updater.SwapFailed, "pythonw"):
            updater.swap(self.install, self.new, self.backup, "1.0.1")
        self.assertEqual(tree(self.install), self.before)

    def test_release_with_players_files_is_refused(self):
        write(os.path.join(self.new, "native", "x"), "x")
        with self.assertRaises(updater.SwapFailed):
            updater.swap(self.install, self.new, self.backup, "1.0.1")
        self.assertEqual(tree(self.install), self.before)

    def test_undo_after_the_swap(self):
        journal = updater.swap(self.install, self.new, self.backup, "1.0.1")
        self.assertEqual(updater.undo(self.install, self.new, self.backup, journal["new"], journal["old"]), [])
        self.assertEqual(tree(self.install), self.before)

    def test_move_retries_while_a_file_is_held(self):
        src, dst = os.path.join(self.tmp.name, "a"), os.path.join(self.tmp.name, "b")
        write(src, "x")
        real = os.rename
        n = {"i": 0}

        def held(s, d):
            n["i"] += 1
            if n["i"] < 3:
                e = PermissionError(13, "held")
                e.winerror = 32
                raise e
            real(s, d)
        with mock.patch.object(updater.os, "rename", held):
            updater.move_with_retry(src, dst, timeout=5)
        self.assertTrue(os.path.exists(dst))
        write(src, "y")
        with self.assertRaises(FileExistsError):                     # never over an existing file
            updater.move_with_retry(src, dst)


class SwapStep(unittest.TestCase):
    """The detached step: a real Python process runs updater.py --apply, as after the launcher closed."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="t5dr_update_test_")
        self.install = os.path.join(self.tmp, "T5DR-Online-1.0.0")
        make_install(self.install)
        self.sroot = self.install + ".update"
        self.new = os.path.join(self.sroot, "new", "T5DR-Online-1.0.1")
        make_new(self.new)
        self.before = tree(self.install)

    def tearDown(self):
        # the stand-in launcher the step started (cwd = the install) may still be ending
        for _ in range(100):
            shutil.rmtree(self.tmp, ignore_errors=True)
            if not os.path.exists(self.tmp):
                break
            time.sleep(0.1)

    def run_step(self, launcher_code):
        """The 'launcher' the step starts is a tiny Python program (no window on this PC)."""
        staged = {"sroot": self.sroot, "new": self.new}
        launch = [sys.executable, "-c", launcher_code]
        proc = updater.start_swap(staged, "1.0.0", "1.0.1", out_dir=os.path.join(self.install, "native"),
                                  root=self.install, wait_pid=0, python=sys.executable, launch=launch)
        proc.wait(90)
        return proc.returncode, json.load(open(os.path.join(self.sroot, "result.json")))

    def no_scripts(self):
        for d in (self.install, self.sroot):
            for dp, _, fns in os.walk(d):
                self.assertFalse([f for f in fns if f.lower().endswith(SCRIPT_EXT)], dp)

    def test_update_and_confirm(self):
        code = "import os; open(os.environ['T5DR_UPDATE_CONFIRM'], 'w').write('ok')"
        rc, res = self.run_step(code)
        self.assertEqual(rc, 0, open(os.path.join(self.sroot, "swap.log")).read())
        self.assertTrue(res["ok"])
        self.assertEqual(res["phase"], "done")
        self.assertEqual(updater.local_version(self.install), "1.0.1")
        self.assertFalse(os.path.exists(os.path.join(self.sroot, "backup")))     # removed once confirmed
        self.assertEqual(tree(os.path.join(self.install, "native")),
                         {k[len("native/"):]: v for k, v in self.before.items() if k.startswith("native/")})
        self.no_scripts()
        # the new launcher reports it and cleans up
        ((sroot, r),) = updater.pending_results(self.install)
        self.assertTrue(updater.cleanup(sroot, r, logs_dir=os.path.join(self.install, "native", "logs")))
        self.assertFalse(os.path.exists(self.sroot))
        logs = os.listdir(os.path.join(self.install, "native", "logs"))
        self.assertTrue(any(f.startswith("update-") for f in logs), logs)

    def test_new_launcher_that_does_not_start_is_rolled_back(self):
        rc, res = self.run_step("import sys; sys.exit(1)")
        self.assertEqual(rc, 6, open(os.path.join(self.sroot, "swap.log")).read())
        self.assertFalse(res["ok"])
        self.assertTrue(res["rolled_back"])
        self.assertEqual(tree(self.install), self.before)
        self.no_scripts()

    def test_program_still_running_from_the_folder(self):
        plan = {"install": self.install, "new": self.new, "backup": os.path.join(self.sroot, "backup"),
                "from": "1.0.0", "to": "1.0.1", "wait_pid": 0, "launch": [sys.executable, "-c", "pass"]}
        path = os.path.join(self.sroot, "plan.json")
        write(path, json.dumps(plan))
        game = (4242, os.path.join(self.install, "native", "build", "cmake", "t5dr.exe"))
        with mock.patch.object(updater.time, "time", side_effect=[0, 0] + [100] * 50), \
                mock.patch.object(updater.time, "sleep"):
            rc = updater.apply_plan(path, list_processes=lambda dirs, exclude=(): [game])
        self.assertEqual(rc, 4)
        res = json.load(open(os.path.join(self.sroot, "result.json")))
        self.assertFalse(res["ok"])
        self.assertFalse(res["changed"])
        self.assertIn("t5dr.exe", res["error"])
        self.assertEqual(tree(self.install), self.before)


# The old release's launcher in ConfirmAfterStart: notes that it was started (the swap step starts it after a
# rollback) and ends.
OLD_LAUNCHER = r'''
import json, os, threading
deadline = threading.Timer(45, lambda: os._exit(90))
deadline.daemon = True
deadline.start()
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
marker = os.path.join(here, "native", "old-launcher-started")
with open(marker + ".tmp", "w") as f:
    info = json.loads(open(os.path.join(here, "release.json")).read())
    json.dump(dict(info, pid=os.getpid()), f)
os.replace(marker + ".tmp", marker)
'''

# The new release's launcher: a real Tk main loop with the real Updater of this tree (launcher/updater.py is
# copied into the new release), App.on_close as t5dr_launcher.App's (it confirms), and controlled endings.
NEW_LAUNCHER = r'''
import json, os, sys, threading
MODE = %r
deadline = threading.Timer(2 if MODE == "deadline" else 45, lambda: os._exit(90))
deadline.daemon = True
deadline.start()
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
marker = os.path.join(here, "native", "new-launcher-process.json")
with open(marker + ".tmp", "w") as f:
    json.dump({"pid": os.getpid()}, f)
os.replace(marker + ".tmp", marker)
import tkinter as tk
sys.path.insert(0, os.path.join(here, "launcher"))
import updater

class App(tk.Tk):
    readonly = True                 # no update check and no report: the test reads the swap step's result

    def on_close(self):             # t5dr_launcher.App.on_close: closed by hand, the update stays
        updater.confirm_started()
        self.destroy()

app = App()
app.withdraw()
updater.Updater(app, root=here)

def stop_if_requested():
    if os.path.exists(os.path.join(here, "native", "stop-test-launcher")):
        app.destroy()
    else:
        app.after(100, stop_if_requested)

app.after(100, stop_if_requested)

def note():                         # what a game or a build started now would inherit
    marker = os.path.join(here, "native", "new-launcher.json")
    with open(marker + ".tmp", "w") as f:
        json.dump({"env": os.environ.get(updater.CONFIRM_ENV), "pid": os.getpid()}, f)
    os.replace(marker + ".tmp", marker)

app.after(1000, note)
if MODE == "deadline":              # a blocked Tk callback cannot prevent the child watchdog
    def block():
        with open(os.path.join(here, "native", "blocked-test-callback"), "w") as f:
            f.write("blocked\n")
        threading.Event().wait(60)
    app.after(500, block)
elif MODE == "dies":                # 1.1.5: SystemExit out of a Tk callback 2 s after the start
    app.after(2000, lambda: sys.exit(1))
elif MODE == "closed":              # the player closes it after 3 s (WM_DELETE_WINDOW -> on_close)
    app.after(3000, app.on_close)
elif MODE == "hang":                # cleanup must stop a confirmed launcher that never closes
    pass
else:                               # runs on, ends by itself later
    app.after(updater.CONFIRM_AFTER_MS + 2000, app.destroy)
app.mainloop()
'''


def bundled_python(folder):
    """folder/python/pythonw.exe that really runs: the venv redirector of this Python plus a pyvenv.cfg (the
    release's python/ is a whole CPython; this starts in milliseconds and is a few hundred KB). None if this
    Python has no redirector."""
    nt = os.path.join(sys.base_prefix, "Lib", "venv", "scripts", "nt")
    if os.name != "nt" or not os.path.exists(os.path.join(nt, "pythonw.exe")):
        return None
    d = os.path.join(folder, "python")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for exe in ("python.exe", "pythonw.exe"):
        shutil.copy2(os.path.join(nt, exe), os.path.join(d, exe))
    with open(os.path.join(d, "pyvenv.cfg"), "w") as f:
        f.write(f"home = {sys.base_prefix}\ninclude-system-site-packages = false\n")
    return os.path.join(d, "pythonw.exe")


@unittest.skipUnless(os.name == "nt", "Windows detached swap and launcher processes")
class ConfirmAfterStart(unittest.TestCase):
    """1.1.5's launcher closed 2 s after its start but had confirmed the update after 0.3 s, so the swap step
    kept it. Now the new launcher confirms after CONFIRM_AFTER_MS or when closed by hand. Real processes: the
    swap step (updater.py --apply), the new launcher (a Tk main loop with the real Updater) and, after a
    rollback, the old launcher. The program-only fixture uses the running Python for both launchers;
    this does not establish bundled-python redirector/package acceptance."""

    def setUp(self):
        try:
            import tkinter
            tkinter.Tcl()
        except Exception as e:      # noqa: BLE001
            self.skipTest(f"no Tcl/Tk: {e}")
        self.tmp = tempfile.mkdtemp(prefix="t5dr_confirm_test_")
        self.install = os.path.join(self.tmp, "T5DR-Online-1.0.0")
        self.sroot = self.install + ".update"
        self.new = os.path.join(self.sroot, "new", "T5DR-Online-1.0.1")
        for folder, version in ((self.install, "1.0.0"), (self.new, "1.0.1")):
            write(os.path.join(folder, "release.json"), json.dumps({"version": version}))
            write(os.path.join(folder, "launcher", "t5dr_launcher.pyw"), "# synthetic program\n")
        os.makedirs(os.path.join(self.install, "native"))
        write(os.path.join(self.install, "launcher", "t5dr_launcher.pyw"), OLD_LAUNCHER)
        shutil.copy2(os.path.join(ROOT, "launcher", "updater.py"), os.path.join(self.new, "launcher", "updater.py"))
        self.before = {k: v for k, v in tree(self.install).items() if not k.startswith("native/")}

    def close_launchers(self, timeout=30):
        # These launchers use an interpreter outside self.tmp, so executable-path
        # scans cannot find them. Request a cooperative stop, then check their PIDs.
        # Each child also has an independent 45-second process-exit deadline.
        write(os.path.join(self.install, "native", "stop-test-launcher"), "stop\n")
        pids = {self.swap_proc.pid} if hasattr(self, "swap_proc") else set()
        end = time.monotonic() + max(5, timeout)
        while True:
            for name in ("new-launcher-process.json", "old-launcher-started"):
                try:
                    with open(os.path.join(self.install, "native", name), encoding="utf-8") as f:
                        pids.add(int(json.load(f)["pid"]))
                except (OSError, ValueError, KeyError):
                    pass
            busy = [pid for pid in pids if not updater.wait_for_exit(pid, 0)]
            if not busy or time.monotonic() >= end:
                break
            time.sleep(0.1)
        self.assertEqual(busy, [], f"test launchers did not stop: {busy}")
        if hasattr(self, "swap_proc"):
            self.swap_proc.wait(timeout=5)

    def tearDown(self):
        self.close_launchers()
        for _ in range(100):
            shutil.rmtree(self.tmp, ignore_errors=True)
            if not os.path.exists(self.tmp):
                break
            time.sleep(0.1)

    def update(self, mode):
        write(os.path.join(self.new, "launcher", "t5dr_launcher.pyw"), NEW_LAUNCHER % mode)
        staged = {"sroot": self.sroot, "new": self.new}
        t0 = time.time()
        proc = self.swap_proc = updater.start_swap(staged, "1.0.0", "1.0.1", out_dir=os.path.join(self.install, "native"),
                                  root=self.install, wait_pid=0, python=sys.executable,
                                  launch=[sys.executable, "-B", os.path.join(self.install, "launcher",
                                                                          "t5dr_launcher.pyw")])
        proc.wait(updater.CONFIRM_WAIT + 60)
        with open(os.path.join(self.sroot, "swap.log"), encoding="utf-8") as f:
            log = f.read()
        with open(os.path.join(self.sroot, "result.json"), encoding="utf-8") as f:
            return proc.returncode, json.load(f), log, time.time() - t0

    def native(self, name, timeout=20.0):
        p = os.path.join(self.install, "native", name)
        end = time.monotonic() + timeout
        while time.monotonic() < end and not os.path.exists(p):
            time.sleep(0.1)
        if not os.path.exists(p):
            return None
        # The child publishes its closed marker atomically; existence is ready.
        with open(p, encoding="utf-8") as f:
            return f.read()

    def test_a_launcher_that_ends_after_2_s_is_rolled_back(self):
        rc, res, log, _ = self.update("dies")
        self.assertEqual(rc, 6, log)
        self.assertFalse(res["ok"])
        self.assertEqual(res["phase"], "undone", log)
        self.assertTrue(res["rolled_back"], log)
        self.assertIn("the new launcher did not start; putting the old files back", log)
        self.assertEqual({k: v for k, v in tree(self.install).items() if not k.startswith("native/")},
                         self.before)                                   # the old program files, byte for byte
        self.assertEqual(json.loads(self.native("old-launcher-started"))["version"], "1.0.0", log)
        # the marker left the environment at the start: what the launcher started meanwhile does not confirm
        self.assertIsNone(json.loads(self.native("new-launcher.json"))["env"])

    def test_closed_by_hand_after_3_s_keeps_the_update(self):
        rc, res, log, secs = self.update("closed")
        self.assertEqual(rc, 0, log)
        self.assertTrue(res["ok"])
        self.assertEqual(res["phase"], "done", log)
        self.assertIn("the launcher confirmed", log)
        self.assertLess(secs, updater.CONFIRM_AFTER_MS / 1000, log)      # did not wait for the 15 s
        self.assertEqual(updater.local_version(self.install), "1.0.1")
        self.assertFalse(os.path.exists(os.path.join(self.sroot, "backup")))
        self.assertIsNone(self.native("old-launcher-started", timeout=2))

    def test_a_launcher_that_runs_on_confirms_after_15_s(self):
        rc, res, log, secs = self.update("runs")
        self.assertEqual(rc, 0, log)
        self.assertEqual(res["phase"], "done", log)
        self.assertIn("the launcher confirmed", log)
        self.assertGreaterEqual(secs, updater.CONFIRM_AFTER_MS / 1000, log)
        self.assertEqual(updater.local_version(self.install), "1.0.1")
        self.assertIsNone(self.native("old-launcher-started", timeout=2))

    def test_cleanup_stops_a_confirmed_launcher_that_is_still_running(self):
        rc, res, log, _ = self.update("hang")
        self.assertEqual((rc, res["phase"]), (0, "done"), log)
        pid = json.loads(self.native("new-launcher-process.json"))["pid"]
        self.assertFalse(updater.wait_for_exit(pid, 0))
        self.close_launchers(timeout=0)
        self.assertTrue(updater.wait_for_exit(pid, 0))

    def test_child_deadline_stops_an_unresponsive_test_launcher(self):
        rc, res, log, _ = self.update("deadline")
        self.assertEqual((rc, res["phase"], res["rolled_back"]), (6, "undone", True), log)
        self.assertEqual(self.native("blocked-test-callback"), "blocked\n")
        pid = json.loads(self.native("new-launcher-process.json"))["pid"]
        self.assertTrue(updater.wait_for_exit(pid, 0))

    def test_the_launcher_confirms_on_close(self):
        with open(os.path.join(ROOT, "launcher", "t5dr_launcher.pyw"), encoding="utf-8") as f:
            src = f.read()
        body = src[src.index("    def on_close(self):"):]
        body = body[:body.index("\n    def ", 10) if "\n    def " in body[10:] else len(body)]
        self.assertIn("updater.confirm_started()", body)
        # before anything that could raise on the way out (the tabs' own on_close, the settings file)
        self.assertLess(body.index("updater.confirm_started()"), body.index("self.save_settings()"))


# --------------------------------------------------------------------------- never while playing

class Busy(unittest.TestCase):
    def app(self, **kw):
        game = mock.Mock()
        game.running.return_value = kw.pop("game_running", False)
        online = mock.Mock(spec=["host_proc", "match", "driver", "client"])
        online.host_proc = kw.pop("host_proc", None)
        online.match = kw.pop("match", None)
        online.driver = mock.Mock(ticket=kw.pop("ticket", None))
        online.client = mock.Mock(me={"status": kw.pop("status", "idle")})
        return mock.Mock(build=kw.pop("build", None), game=game, online=online,
                         settings=mock.Mock(out_dir="C:/x/native"))

    def test_reasons(self):
        none = lambda dirs, exclude=(): []      # noqa: E731
        self.assertIsNone(updater.busy_reason(self.app(), list_processes=none))
        self.assertIsNone(updater.busy_reason(self.app(status="room"), list_processes=none))
        for kw, word in ((dict(build=object()), "build"), (dict(game_running=True), "game"),
                         (dict(status="queue"), "online"), (dict(status="playing"), "online"),
                         (dict(status="match"), "online"), (dict(match={"id": 1}), "match"),
                         (dict(ticket="t1"), "match"), (dict(host_proc=object()), "Host")):
            self.assertIn(word, updater.busy_reason(self.app(**kw), list_processes=none), kw)
        other = lambda dirs, exclude=(): [(9, r"C:\x\native\build\cmake\t5dr.exe")]   # noqa: E731
        self.assertIn("t5dr.exe", updater.busy_reason(self.app(), list_processes=other))

    @unittest.skipUnless(os.name == "nt", "Windows process list")
    def test_process_list_sees_this_python(self):
        here = os.path.dirname(sys.executable)
        pids = [p for p, _ in updater.processes_under([here])]
        self.assertIn(os.getpid(), pids)
        self.assertNotIn(os.getpid(), [p for p, _ in updater.processes_under([here], exclude={os.getpid()})])


# --------------------------------------------------------------------------- around it

class Around(unittest.TestCase):
    def test_stage_folder_is_next_to_the_install(self):
        self.assertEqual(updater.stage_roots(r"C:\Games\T5DR")[0], r"C:\Games\T5DR.update")
        self.assertEqual(updater.stage_roots("C:\\")[-1], "C:\\.update")
        self.assertEqual(len(updater.stage_roots("C:\\")), 1)

    def test_cleanup_keeps_a_backup_that_was_not_restored(self):
        with tempfile.TemporaryDirectory() as d:
            s = os.path.join(d, "x.update")
            write(os.path.join(s, "backup", "launcher", "a.py"), "x")
            self.assertFalse(updater.cleanup(s, {"ok": False, "changed": True, "rolled_back": False}))
            self.assertTrue(os.path.exists(os.path.join(s, "backup", "launcher", "a.py")))
            self.assertTrue(updater.cleanup(s, {"ok": False, "changed": False}))

    def test_release_ships_the_updater(self):
        with open(os.path.join(ROOT, "tools", "package_release.py"), encoding="utf-8") as f:
            self.assertIn('"launcher/updater.py"', f.read())

    def test_play_tab_asks_for_one_build_after_a_code_change(self):
        import core
        with tempfile.TemporaryDirectory() as out:
            write(os.path.join(out, "build", "cmake", "t5dr.exe"), b"MZ")
            write(os.path.join(out, "game", "EBOOT.elf"), b"x")
            write(os.path.join(out, "build", "t5dr_build.json"), json.dumps({"code_id": "old"}))
            with mock.patch.object(core.build_game, "sha1", return_value=core.build_game.ELF_SHA1), \
                    mock.patch.object(core.build_game, "code_id", return_value="new"):
                st = core.game_state(out)
        self.assertTrue(st["needs_rebuild"])
        self.assertIn("Build the game once (about 2 minutes)", st["text"])

    def test_rebuild_hint_from_the_release_notes(self):
        with tempfile.TemporaryDirectory() as out:
            rel = {"code_id": "0123456789abcdef"}
            self.assertIsNone(updater.rebuild_needed(rel, out))                    # never built
            write(os.path.join(out, "build", "t5dr_build.json"), json.dumps({"code_id": "0123456789abcdef"}))
            self.assertFalse(updater.rebuild_needed(rel, out))
            self.assertTrue(updater.rebuild_needed({"code_id": "fedcba9876543210"}, out))
            self.assertIsNone(updater.rebuild_needed({"code_id": None}, out))


if __name__ == "__main__":
    unittest.main()
