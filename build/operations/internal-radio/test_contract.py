"""Focused nonprivileged tests of actual stored DNS data and rollback ordering."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("radio_batch", Path(__file__).with_name("batch.py"))
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)


class Backend:
    def __init__(self):
        self.data = {name: {"CNAME": {"ttl": 300, "values": [batch.ZONE + "."]}}
                     for name in batch.STATIONS}
        self.calls = []

    def records(self):
        return copy.deepcopy(self.data)

    def delete(self, name, kind):
        self.calls.append(("delete", name, kind))
        del self.data[name][kind]

    def replace(self, name, kind, value):
        assert kind == "CNAME" or "CNAME" not in self.data[name]
        assert kind != "CNAME" or not self.data[name]
        self.calls.append(("replace", name, kind))
        self.data[name][kind] = copy.deepcopy(value)


class Contracts(unittest.TestCase):
    def test_actual_zone_exports_ignore_signature_payload_types(self):
        evidence = json.loads(Path(sys.argv_fixture).read_text())
        expected = Backend().records()
        for jail in ("ns1", "ns2"):
            text = "\n".join(evidence["stored_dns_records"][jail]["records"])
            self.assertEqual(batch.parse_zone(text), expected)

    def test_cname_cutover_and_partial_failure_restore(self):
        backend = Backend()
        before = backend.records()
        original_replace = backend.replace

        def partial(name, kind, value):
            if len(backend.calls) == 4:
                raise RuntimeError("Injected second-station partial mutation")
            original_replace(name, kind, value)

        backend.replace = partial
        with self.assertRaises(RuntimeError):
            batch.replace_records(backend, batch.desired_records())
        backend.replace = original_replace
        batch.replace_records(backend, before)
        self.assertEqual(backend.records(), before)
        batch.replace_records(backend, batch.desired_records())
        self.assertEqual(backend.records(), batch.desired_records())
        calls = len(backend.calls)
        batch.replace_records(backend, batch.desired_records())
        self.assertEqual(len(backend.calls), calls)

    def test_hls_relative_and_same_origin_only(self):
        base = "https://radio.skydancerfamily.net/hls/live.m3u8"
        self.assertEqual(batch.hls_url(base, "hls.m3u8"), "/hls/hls.m3u8")
        self.assertEqual(batch.hls_url(base, "/hls/radio_skydancer/init.mp4"), "/hls/radio_skydancer/init.mp4")
        for ref in ("http://radio.skydancerfamily.net/hls/a.ts", "https://foreign.invalid/hls/a.ts",
                    "//radio.skydancerfamily.net:9443/hls/a.ts", "/admin.html"):
            with self.assertRaises(RuntimeError):
                batch.hls_url(base, ref)


if __name__ == "__main__":
    sys.argv_fixture = sys.argv.pop(1)
    unittest.main()
