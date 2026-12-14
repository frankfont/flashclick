import unittest
from pathlib import Path
from unittest.mock import patch

import flashclick

IMAGES_DIR = Path(flashclick.__file__).parent / "assets" / "images"


def make_app(paths, current):
    app = flashclick.FlashClick.__new__(flashclick.FlashClick)
    app.image_paths = paths
    app.image_surfaces = {p: object() for p in paths}
    app.image_path = current
    app.image_surface = app.image_surfaces[current]
    return app


class RandomImageTests(unittest.TestCase):
    def test_switch_never_repeats_current_image(self):
        app = make_app(["a", "b", "c"], "a")
        for _ in range(50):
            previous = app.image_path
            app._switch_to_random_image()
            self.assertNotEqual(app.image_path, previous)
            self.assertIs(app.image_surface, app.image_surfaces[app.image_path])

    def test_switch_with_single_image_keeps_it(self):
        app = make_app(["only"], "only")
        app._switch_to_random_image()
        self.assertEqual(app.image_path, "only")

    def test_image_files_come_from_images_folder(self):
        app = make_app(["a"], "a")
        files = app._get_image_files()
        self.assertTrue(files)
        self.assertTrue(all("assets/images/" in f for f in files))

    def test_random_interval_requires_random_images(self):
        self.assert_cli_error("--random-interval", "5")

    def test_random_interval_must_be_positive(self):
        for value in ("0", "-3", "nan"):
            with self.subTest(value=value):
                self.assert_cli_error("-r", "-ri", value)

    def test_random_interval_is_passed_to_application(self):
        for args, expected in ((["-r"], 10), (["-r", "--random-interval", "2.5"], 2.5)):
            with self.subTest(args=args):
                with patch("sys.argv", ["flashclick.py", "--mode", "passive", "--hz", "40", "-s", "s.wav", "-m", "--duration", "60", *args]), \
                        patch("builtins.input", return_value="y"), \
                        patch.object(flashclick, "FlashClick") as app, \
                        patch("sys.stdout"):
                    flashclick.main()
                self.assertEqual(app.call_args.kwargs["random_interval"], expected)

    def run_menu(self, offset):
        """Pick the random option `offset` places after the last image; return (printed, kwargs)."""
        count = len(list(IMAGES_DIR.rglob("*.svg")))
        with patch("sys.argv", ["flashclick.py", "--mode", "passive", "--hz", "40", "-s", "s.wav", "-m", "--duration", "60"]), \
                patch("builtins.input", side_effect=["y", str(count + offset)]), \
                patch.object(flashclick, "FlashClick") as app, \
                patch("sys.stdout") as out:
            flashclick.main()
        printed = "".join(c.args[0] for c in out.write.call_args_list)
        return count, printed, app.call_args.kwargs

    def test_random_any_menu_option_uses_all_folders(self):
        count, printed, kwargs = self.run_menu(1)
        self.assertIn(f"{count + 1}. RANDOM ANY", printed)
        self.assertTrue(kwargs["random_images"])
        self.assertIsNone(kwargs["random_folder"])
        self.assertIsNone(kwargs["image_path"])

    def test_random_folder_menu_options_limit_to_folder(self):
        folders = sorted({f.relative_to(IMAGES_DIR).parts[0] for f in IMAGES_DIR.rglob("*.svg")
                          if len(f.relative_to(IMAGES_DIR).parts) > 1})
        for n, folder in enumerate(folders, 2):
            with self.subTest(folder=folder):
                count, printed, kwargs = self.run_menu(n)
                self.assertIn(f"{count + n}. RANDOM {folder}", printed)
                self.assertTrue(kwargs["random_images"])
                self.assertEqual(kwargs["random_folder"], folder)

    def test_image_files_can_be_limited_to_folder(self):
        files = make_app(["a"], "a")._get_image_files("words")
        self.assertTrue(files)
        self.assertTrue(all("assets/images/words/" in f for f in files))

    def test_numbered_image_choice_keeps_random_mode_off(self):
        with patch("sys.argv", ["flashclick.py", "--mode", "passive", "--hz", "40", "-s", "s.wav", "-m", "--duration", "60"]), \
                patch("builtins.input", side_effect=["y", "1"]), \
                patch.object(flashclick, "FlashClick") as app, \
                patch("sys.stdout"):
            flashclick.main()
        self.assertFalse(app.call_args.kwargs["random_images"])
        self.assertTrue(app.call_args.kwargs["image_path"].endswith(".svg"))

    def assert_cli_error(self, *args):
        with patch("sys.argv", ["flashclick.py", "--mode", "passive", *args]), patch("sys.stderr"):
            with self.assertRaises(SystemExit) as error:
                flashclick.main()
        self.assertEqual(error.exception.code, 2)

    def test_random_images_conflicts_with_image(self):
        self.assert_cli_error("-r", "-i", "x.svg")


if __name__ == "__main__":
    unittest.main()
