import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from subtitle_check import clean, compare, parse

HERE = Path(__file__).resolve().parent
HEAD = "1\n00:00:01,000 --> 00:00:02,000\n"


def example(name):
    return (HERE / "examples" / name).read_text(encoding="utf-8")


class SubtitleTests(unittest.TestCase):
    def test_translated_cues_match(self):
        self.assertEqual(compare(example("source.en.srt"), example("translation.zh.srt")), [])

    def test_exact_drift(self):
        self.assertEqual(compare(example("source.en.srt"), example("drift.zh.srt")),
                         ["cue 2: start +0 ms, end +250 ms"])

    def test_preserve_file_layout(self):
        before = "\ufeff" + HEAD.replace("\n", "\r\n") + "First.\r\n<i>Second.</i>  \r\n"
        self.assertEqual(clean(before, "en"), before.replace("Second.", "Second"))

    def test_question_ellipsis_initials(self):
        for ending in ["What?", "Wait...", "好！", "هل؟", "Wait…", "U.S.", "。", "完。。"]:
            with self.subTest(ending=ending):
                self.assertEqual(clean(HEAD+ending, "zh"), HEAD+ending)

    def test_language_and_limit(self):
        for lang, line in [("zh", "好。"), ("ja", "はい。"), ("hi", "हाँ।"),
                           ("ar", "أهلا."), ("id", "Halo."), ("ko", "안녕."), ("en", "Hi.")]:
            self.assertEqual(clean(HEAD+line, lang, len(line)), HEAD+line[:-1])
            self.assertEqual(clean(HEAD+line, lang, len(line)-1), HEAD+line)
        self.assertEqual(clean(HEAD+"好。", "en"), HEAD+"好。")

    def test_invalid_format(self):
        for text in ["", HEAD, HEAD+"x\n"+HEAD+"y", HEAD+"x\n\n"+HEAD+"y",
                     HEAD.replace("02,", "01,")+"x", HEAD.replace(":02,", ":75,")+"x"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)

    def test_count_and_id(self):
        self.assertEqual(len(compare(example("source.en.srt"), "8"+HEAD+"x")), 2)

    def test_overlap_is_valid(self):
        second = HEAD.replace("1\n", "2\n", 1)
        self.assertEqual(len(parse(HEAD+"x\n\n"+second+"y")), 2)

    def test_clean_twice(self):
        result = clean(example("translation.zh.srt"), "zh")
        self.assertEqual(result, clean(result, "zh"))

    def test_cli_protects_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "captions.srt"
            original = (HEAD+"Original.").encode()
            path.write_bytes(original)
            run = subprocess.run([sys.executable, HERE/"subtitle_check.py", "clean", path, path,
                                  "--lang", "en"], capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
