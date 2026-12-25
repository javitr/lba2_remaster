import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from PIL import Image

import play


class PlayTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.out = root / "out"
        self.work = root / "remaster-work"
        self.script = root / "route.txt"
        self.script.write_text("# walk\n cube 42 # street\nwait 7\nshot entry\n\nshot door\n", "utf-8")
        self.crash = self.missing = None
        self.barrier = None
        work_patch = patch.object(play.R, "WORK", self.work)
        run_patch = patch.object(play.R, "run", side_effect=self.fake_run)
        work_patch.start()
        self.run_game = run_patch.start()
        self.addCleanup(work_patch.stop)
        self.addCleanup(run_patch.stop)

    def fake_run(self, folder, binary, screen, settings, options, ticks):
        self.assertEqual(play.R.HD, binary)
        self.assertEqual(str(self.work / self.packs), os.environ["LBA2_HD_PACKS"])
        if self.barrier:
            self.barrier.wait(timeout=5)
        if folder.name == self.crash:
            raise RuntimeError("engine exited 7")
        for line in Path(options[3]).read_text("utf-8").splitlines():
            if line.startswith("screenshot "):
                shot = Path(line.split(" ", 1)[1])
                if (folder.name, shot.stem) != self.missing:
                    Image.new("RGB", (1280, 960), "red").save(shot)
        return {"renderer": settings["Renderer"]}, "[hd] pack unusable\n[hd] pack unusable"

    def play(self, *args, packs="packs-twinsen", default_out=False):
        self.packs = packs
        options = [] if default_out else ["--out", str(self.out)]
        output = io.StringIO()
        with redirect_stdout(output):
            code = play.main([str(self.script), *options, *args])
        return code, output.getvalue().splitlines()

    def test_expansion_defaults_and_parallel_runs(self):
        self.barrier = Barrier(2)
        code, lines = self.play(default_out=True)
        self.assertEqual(0, code)
        sheet = Path(lines[-1])
        self.assertEqual(self.work / "runs", sheet.parent.parent)
        self.assertRegex(sheet.parent.name, r"^\d{8}-\d{6}-route$")
        self.assertEqual(3, len(lines))
        self.assertEqual(1, "\n".join(lines).count("[hd] pack unusable"))
        self.assertIn("renderer: 0 -> 1", lines[1])
        for call in self.run_game.call_args_list:
            folder, _, screen, settings, options, ticks = call.args
            self.assertEqual(71, ticks)
            self.assertEqual(["--resolution", "640x480", "--exec-file"], options[:3])
            self.assertEqual("--headless" if folder.name == "soft" else "--headless-gpu", screen)
            self.assertEqual(dict(zip(play.KEYS, play.MODES[folder.name])), settings)
            self.assertEqual(
                ["cube 42", "wait 7", f"screenshot {(folder / 'entry.png').as_posix()}", "wait 2",
                 f"screenshot {(folder / 'door.png').as_posix()}", "wait 2", "status"],
                Path(options[3]).read_text("utf-8").splitlines(),
            )

    def test_refusals(self):
        self.out.mkdir()
        saved = self.out / "keep.txt"
        saved.write_text("keep", "ascii")
        for args, message in [((), "output directory is not empty"),
                              (("--modes", "soft,missing"), "valid modes: soft, off, hd, hd4, wide")]:
            with self.subTest(args=args), redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit) as caught:
                    self.play(*args)
                self.assertEqual(2, caught.exception.code)
                self.assertIn(message, errors.getvalue())
        self.assertEqual("keep", saved.read_text("ascii"))
        self.run_game.assert_not_called()

    def test_sheet_limits_and_options(self):
        self.script.write_text("shot one\nshot two\nshot three\nshot four\n", "utf-8")
        code, _ = self.play("--modes", "soft,off,hd,hd4,wide", "--packs", "packs-other",
                            "--resolution", "800x600", "--crop", "1", "1", "639", "479",
                            "--ticks", "90", packs="packs-other")
        self.assertEqual(0, code)
        for call in self.run_game.call_args_list:
            folder, _, _, _, options, ticks = call.args
            self.assertEqual("1144x480" if folder.name == "wide" else "800x600", options[1])
            self.assertEqual(90, ticks)
        with Image.open(self.out / "sheet.png") as sheet:
            self.assertLessEqual(sheet.width, 1600)
            self.assertLessEqual(sheet.height, 1600)
            self.assertGreater(sheet.width, 1280)
            self.assertGreater(sheet.height, 960)
            self.assertEqual((255, 0, 0), sheet.getpixel((100, 100)))

    def test_exit_code_names_crash_and_missing_shot(self):
        self.crash = "off"
        self.missing = ("hd", "door")
        code, lines = self.play("--modes", "soft,off,hd")
        self.assertEqual(1, code)
        self.assertEqual("off: run failed: engine exited 7; missing shots: entry, door", lines[1])
        self.assertIn("missing shots: door", lines[2])
        self.assertTrue(Path(lines[-1]).is_file())


if __name__ == "__main__":
    unittest.main()
