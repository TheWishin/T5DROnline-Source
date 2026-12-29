"""tools/package_release.py: a release that changes nothing the runtime is built from ships the runtime of the release
before, byte for byte (docs/RELEASING.md "Keeping the runtime"). No toolchain and no network needed."""
import hashlib
import io
import os
import tempfile
import unittest
import zipfile
from unittest import mock

from helpers import load_tool, put

package = load_tool("package_release")
SOURCES = {"CMakeLists.txt": b"project(t5dr)\n", "src/netplay/a.cpp": b"int a;\n", "deps/ps3recomp/libs/b.c": b"int b;\n"}


class Answer(io.BytesIO):
    def __init__(self, data, start, end, size):
        super().__init__(data[start:end + 1])
        self.headers = {"Content-Range": f"bytes {start}-{end}/{size}"}

    def geturl(self):
        return "https://files.example/real.zip"


class KeptRuntime(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.stage = os.path.join(self.dir, "stage")
        self.write(self.stage, SOURCES)
        self.files = {"runtime/t5dr.exe": b"MZ runtime" * 50, "runtime/t5dr.lib": b"lib",
                      "runtime/sse2/t5dr.exe": b"MZ old PCs" * 50, "runtime/sse2/t5dr.lib": b"lib"}
        self.zip = os.path.join(self.dir, "old.zip")
        with zipfile.ZipFile(self.zip, "w", zipfile.ZIP_DEFLATED) as z:
            for rel, data in self.files.items():
                z.writestr("T5DR-Online-1.0.0/" + rel, data)
        kept = {"version": "1.0.0", "url": "https://files.example/old.zip", "inputs": package.runtime_inputs(self.stage),
                "code_id": "0" * 16, "files": {r: hashlib.sha256(d).hexdigest() for r, d in self.files.items()}}
        for p in (mock.patch.object(package, "KEPT_RUNTIME", kept), mock.patch("builtins.print"),
                  mock.patch.dict(os.environ, {"T5DR_RUNTIME_ZIP": self.zip})):
            p.start()
            self.addCleanup(p.stop)
        self.built = mock.patch.object(package, "build_host").start()
        self.addCleanup(mock.patch.stopall)

    @staticmethod
    def write(folder, files):
        for rel, data in files.items():
            path = os.path.join(folder, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            put(path, data)

    def shipped(self):
        out = {}
        for folder, _, names in os.walk(os.path.join(self.stage, "runtime")):
            for n in names:
                with open(os.path.join(folder, n), "rb") as f:
                    out[os.path.relpath(f.name, self.stage).replace(os.sep, "/")] = f.read()
        return out

    def test_the_same_sources_ship_the_published_files(self):
        self.write(self.stage, {k: v.replace(b"\n", b"\r\n") for k, v in SOURCES.items()})     # a Windows checkout
        package.add_prebuilt_host(self.stage, (None, None), 0, "1.0.1")
        self.assertEqual(self.shipped(), self.files)
        self.built.assert_not_called()

    def test_any_change_to_the_sources_builds_a_new_runtime(self):
        for rel, data in ((k, b"changed") for k in (*SOURCES, "src/new.cpp", "deps/ps3recomp/libs/new.h")):
            with self.subTest(rel):
                self.built.reset_mock()
                self.write(self.stage, {rel: data})
                package.add_prebuilt_host(self.stage, (None, None), 0, "1.0.1")
                self.assertEqual([c.kwargs["baseline"] for c in self.built.call_args_list], [False, True])
                self.assertEqual(self.shipped(), {})
                self.write(self.stage, SOURCES)
                if rel not in SOURCES:
                    os.remove(os.path.join(self.stage, *rel.split("/")))

    def test_rebuild_runtime_and_a_build_without_sse2_do_not_keep_it(self):
        package.add_prebuilt_host(self.stage, (None, None), 0, "1.0.1", rebuild=True)
        package.add_prebuilt_host(self.stage, (None, None), 0, "1.0.1", sse2=False)
        self.assertEqual(self.built.call_count, 3)
        self.assertEqual(self.shipped(), {})

    def test_a_changed_or_missing_file_stops_the_release(self):
        for rel in self.files:
            for data in (b"something else", None):
                with self.subTest(rel=rel, data=data):
                    with zipfile.ZipFile(self.zip, "w") as z:
                        for r, d in self.files.items():
                            if r != rel or data is not None:
                                z.writestr("T5DR-Online-1.0.0/" + r, data if r == rel else d)
                    with self.assertRaises(SystemExit):
                        package.add_prebuilt_host(self.stage, (None, None), 0, "1.0.1")
        put(self.zip, b"not a zip")
        with self.assertRaises(SystemExit):
            package.keep_runtime(self.stage)
        self.built.assert_not_called()

    def test_reads_only_the_parts_it_needs_from_the_web(self):
        with open(self.zip, "rb") as f:
            data = f.read()
        asked = []

        def web(req, timeout):
            start, end = map(int, req.get_header("Range")[6:].split("-"))
            asked.append((req.full_url, end - start + 1))
            return Answer(data, start, end, len(data))

        with zipfile.ZipFile(io.BufferedReader(package.WebFile("https://files.example/old.zip", web), 64)) as z:
            self.assertEqual(z.read("T5DR-Online-1.0.0/runtime/t5dr.lib"), b"lib")
        self.assertEqual(asked[0], ("https://files.example/old.zip", 1))
        self.assertEqual({u for u, _ in asked[1:]}, {"https://files.example/real.zip"})
        self.assertTrue(all(n <= len(data) for _, n in asked))

    def test_no_connection_stops_the_release(self):
        with mock.patch.dict(os.environ), mock.patch.object(package, "WebFile", side_effect=OSError("no network")):
            del os.environ["T5DR_RUNTIME_ZIP"]
            with self.assertRaises(SystemExit):
                package.keep_runtime(self.stage)


if __name__ == "__main__":
    unittest.main()
