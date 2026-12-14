import contextlib
import io
import unittest
from unittest.mock import Mock, patch

import flashclick


class StartupWarningTests(unittest.TestCase):
    def run_main(self, response, *args):
        output = io.StringIO()
        responses = response if isinstance(response, list) else [response]
        with patch("sys.argv", ["flashclick.py", "--mode", "passive", *args]), \
                patch("builtins.input", side_effect=responses) as prompt, \
                patch.object(flashclick, "FlashClick") as app, \
                contextlib.redirect_stdout(output):
            flashclick.main()
        return output.getvalue(), prompt, app

    def test_version_is_shown_before_warning(self):
        with patch.object(flashclick, "VERSION", "1.2.3"):
            output, _, _ = self.run_main("n", "--hz", "40")
        self.assertTrue(output.startswith("flashclick.py version 1.2.3\n"))
        self.assertIn("WARNING:", output)

    def test_warning_requires_acknowledgement_before_application_starts(self):
        for response in ("n", "", "yes"):
            with self.subTest(response=response):
                output, prompt, app = self.run_main(response, "--hz", "60")
                self.assertIn("60 Hz", output)
                self.assertIn("you or someone nearby is at risk of seizures", output)
                prompt.assert_called_once()
                app.assert_not_called()

    def test_acknowledgement_starts_application_with_selected_frequency(self):
        for response in ("Y", "y"):
            with self.subTest(response=response):
                output, prompt, app = self.run_main(
                    response, "--hz", "75", "--image", "image.svg",
                    "--sound", "sound.wav", "--maximize", "--duration", "60"
                )
                self.assertIn("75 Hz", output)
                prompt.assert_called_once()
                self.assertEqual(app.call_args.kwargs["frequency"], 75)
                app.return_value.run.assert_called_once()
                app.return_value.cleanup.assert_called_once()

    def test_eof_does_not_start_application(self):
        with patch("sys.argv", ["flashclick.py", "--mode", "passive", "--hz", "40"]), \
                patch("builtins.input", side_effect=EOFError), \
                patch.object(flashclick, "FlashClick") as app, \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit) as exit_error:
                flashclick.main()
        self.assertEqual(exit_error.exception.code, 1)
        self.assertIn("acknowledgement is required", errors.getvalue())
        app.assert_not_called()

    def test_frequency_prompt_defaults_or_uses_selection(self):
        for choice, frequency in (("", 40), (" 65 ", 65), ("1", 1), ("240", 240)):
            with self.subTest(choice=choice):
                output, prompt, app = self.run_main(
                    [choice, "Y"], "--image", "image.svg",
                    "--sound", "sound.wav", "--maximize", "--duration", "60"
                )
                self.assertIn("default 40", prompt.call_args_list[0].args[0])
                self.assertIn(f"{frequency} Hz", output)
                self.assertEqual(app.call_args.kwargs["frequency"], frequency)
                app.return_value.run.assert_called_once()

    def test_frequency_prompt_retries_invalid_values(self):
        output, prompt, app = self.run_main(
            ["abc", "0", "241", "55", "n"], "--maximize"
        )
        self.assertIn("whole number between 1 and 240", output)
        self.assertEqual(output.count("Please enter a frequency between 1 and 240 Hz."), 2)
        self.assertIn("55 Hz", output)
        self.assertEqual(prompt.call_count, 5)
        app.assert_not_called()

    def test_short_frequency_option_skips_frequency_prompt(self):
        output, prompt, app = self.run_main("n", "-f", "80")
        self.assertIn("80 Hz", output)
        prompt.assert_called_once()
        app.assert_not_called()

    def test_eof_at_frequency_prompt_does_not_start_application(self):
        with patch("sys.argv", ["flashclick.py", "--mode", "passive"]), \
                patch("builtins.input", side_effect=EOFError), \
                patch.object(flashclick, "FlashClick") as app, \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit) as exit_error:
                flashclick.main()
        self.assertEqual(exit_error.exception.code, 1)
        self.assertIn("Frequency input is required", errors.getvalue())
        app.assert_not_called()

    def test_mode_is_prompted_when_not_specified(self):
        output = io.StringIO()
        with patch("sys.argv", [
            "flashclick.py", "--hz", "40", "--image", "happy_face.svg",
            "--sound", "click.wav", "--maximize", "--duration", "60"
        ]), patch("builtins.input", side_effect=["passive", "Y"]), \
                patch.object(flashclick, "FlashClick") as app, \
                contextlib.redirect_stdout(output):
            flashclick.main()
        self.assertIn("Select mode:", output.getvalue())
        self.assertIn("WARNING:", output.getvalue())
        app.return_value.run.assert_called_once()

    def test_passive_duration_menu_defaults_and_choices(self):
        for choice, seconds in (("", 900), ("1", 300), ("2", 600),
                                ("3", 900), ("4", 1800), ("5", 3600),
                                ("6", None)):
            with self.subTest(choice=choice):
                output, _, app = self.run_main(
                    ["Y", choice], "--hz", "40", "--image", "image.svg",
                    "--sound", "sound.wav", "--maximize"
                )
                self.assertIn("15 minutes (default)", output)
                self.assertIn("FOREVER", output)
                self.assertEqual(app.call_args.kwargs["duration"], seconds)

    def test_passive_duration_reprompts_invalid_input(self):
        output, _, app = self.run_main(
            ["Y", "7", "bad", "2"], "--hz", "40", "--image", "image.svg",
            "--sound", "sound.wav", "--maximize"
        )
        self.assertEqual(output.count("Please enter a number between 1 and 6."), 2)
        self.assertEqual(app.call_args.kwargs["duration"], 600)

    def test_duration_argument_skips_menu(self):
        output, prompt, app = self.run_main(
            "Y", "--hz", "40", "--image", "image.svg", "--sound", "sound.wav",
            "--maximize", "--duration", "2.5"
        )
        prompt.assert_called_once()
        self.assertNotIn("Session duration:", output)
        self.assertEqual(app.call_args.kwargs["duration"], 2.5)

    def test_passive_duration_expires_at_exact_boundary(self):
        app = flashclick.FlashClick.__new__(flashclick.FlashClick)
        app.start_time = 0
        app.duration = 1
        with patch("flashclick.pygame.time.get_ticks", return_value=1000), \
                patch.object(app, "render") as render:
            app.run()
        render.assert_not_called()

    def test_forever_duration_runs_until_quit(self):
        app = flashclick.FlashClick.__new__(flashclick.FlashClick)
        app.start_time = 0
        app.duration = None
        app.random_images = False
        app.on_state = True
        app.on_time = 10
        app.state_start_time = 0
        app.clock = Mock()
        app.frequency = 40
        event = flashclick.pygame.event.Event(flashclick.pygame.QUIT)
        with patch("flashclick.pygame.time.get_ticks", return_value=1000), \
                patch("flashclick.pygame.event.get", return_value=[event]), \
                patch.object(app, "render") as render:
            app.run()
        render.assert_called_once()

    def test_eof_at_duration_prompt_does_not_start_application(self):
        with patch("sys.argv", [
            "flashclick.py", "--mode", "passive", "--hz", "40", "--image", "image.svg",
            "--sound", "sound.wav", "--maximize"
        ]), patch("builtins.input", side_effect=["Y", EOFError]), \
                patch.object(flashclick, "FlashClick") as app, \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit) as exit_error:
                flashclick.main()
        self.assertEqual(exit_error.exception.code, 2)
        self.assertIn("Input is required", errors.getvalue())
        app.assert_not_called()


if __name__ == "__main__":
    unittest.main()
