import codecs
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import update_css as css


class UpdateTests(unittest.TestCase):
    def test_collisions_and_constants(self):
        result = css.replacements({
            "key": ["old", "shared", "current"],
            "other": ["shared", "current", "new"],
            "width": ["oldWidth", "500px"],
            "unsafe": ["bad", "foo.bar"],
        })
        self.assertEqual(result, {"key": "current", "old": "current", "other": "new"})

    def test_invalid_feed(self):
        for data in ([], {}, {"a": []}, {"a": [1]}, {"a": ["a{}"]}):
            with self.assertRaises(ValueError):
                css.replacements(data)

    def test_nested_selectors_and_literals(self):
        source = """/* .old */ @import url(a.old);
@media screen {
  .old.oldish:is(.old, [title=".old"]) {
    content: ".old"; background: url(a.old); --test: .old;
    &:has(>.old) { opacity: .5 }
  }
}"""
        expected = source.replace(".old.oldish:is(.old", ".new.oldish:is(.new").replace(">.old", ">.new")
        self.assertEqual(css.rewrite(source, {"old": "new"}), (expected, 3))
        self.assertEqual(css.rewrite(expected, {"old": "new"}), (expected, 0))

    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.css"
            original = codecs.BOM_UTF8 + b"/* theme */\r\n.old {}\r\n"
            path.write_bytes(original)
            mapping = {"old": "_new-"}
            css.update([path], mapping, True)
            self.assertEqual(path.read_bytes(), original)
            with self.assertRaises(ValueError):
                css.update([path, path.with_name("missing.css")], mapping, False)
            self.assertEqual(path.read_bytes(), original)
            css.update([path], mapping, False)
            self.assertEqual(path.read_bytes(), original.replace(b".old", b"._new-"))

    @patch("update_css.time.sleep")
    @patch("update_css.urlopen")
    def test_retry(self, request, sleep):
        request.side_effect = [TimeoutError(), HTTPError("url", 404, "missing", {}, None)]
        with self.assertLogs("steam-css", level="WARNING"), self.assertRaises(HTTPError):
            css.download("stable")
        sleep.assert_called_once_with(1)
        self.assertEqual(request.call_count, 2)


if __name__ == "__main__":
    unittest.main()
