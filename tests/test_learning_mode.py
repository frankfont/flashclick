import contextlib
import io
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import flashclick


class LearningModeTests(unittest.TestCase):
    def test_math_plugin_generates_valid_questions_for_each_topic(self):
        operations = {
            "add": ("+", lambda left, right: left + right),
            "subtract": ("-", lambda left, right: left - right),
            "multiply": ("*", lambda left, right: left * right),
            "divide": ("/", lambda left, right: left // right),
        }
        for topic in ("add", "subtract", "multiply", "divide", "percent"):
            with self.subTest(topic=topic):
                module = flashclick._load_learning_module("Math", topic, {})
                question = module.next_question()
                self.assertEqual(len(question.choices), 4)
                self.assertEqual(len(set(question.choices)), 4)
                self.assertIn(question.answer, question.choices)

                expression = question.prompt[:-4]
                if topic == "percent":
                    percentage, number = expression.split("% of ")
                    expected = int(percentage) * int(number) // 100
                else:
                    operator, calculate = operations[topic]
                    left, right = expression.split(" {} ".format(operator))
                    expected = calculate(int(left), int(right))
                self.assertEqual(question.answer, str(expected))

    def test_custom_geography_questions_cycle_and_offer_valid_choices(self):
        learning_dir = Path(flashclick.__file__).parent / "assets" / "learning" / "geography"
        for filename, count in (("europe_capitals.json", 44),
                                ("usa_state_capitals.json", 50)):
            with self.subTest(filename=filename):
                path = learning_dir / filename
                settings = flashclick._load_learning_config(path)["module_settings"]
                module = flashclick._load_learning_module("CustomQuestions", path.stem, settings)
                expected = {
                    settings["Question format"].format_map(row):
                    row["capital"] for row in settings["data"]
                }
                self.assertEqual(len(expected), count)
                questions = [module.next_question() for _ in range(count * 2)]
                for start in (0, count):
                    self.assertEqual(
                        {question.prompt for question in questions[start:start + count]},
                        set(expected)
                    )
                for question in questions:
                    self.assertEqual(question.answer, expected[question.prompt])
                    self.assertIn(question.answer, question.choices)
                    self.assertEqual(len(question.choices), min(4, count))
                    self.assertTrue(set(question.choices).issubset(set(expected.values())))
                self.assertNotEqual(questions[count - 1].prompt, questions[count].prompt)

    def test_custom_questions_reject_invalid_or_ambiguous_data(self):
        cases = [
            {"Question format": "Capital of {country}?", "data": []},
            {"Question format": "Capital of {country}?", "data": [{"country": "France"}]},
            {"Question format": "Capital of {country}?", "data": [
                {"country": "France", "capital": "Paris", "code": "FR"}
            ]},
            {"Question format": "Capital of {country.name}?", "data": [
                {"country": "France", "capital": "Paris"}
            ]},
            {"Question format": "Capital of {country}?", "data": [
                {"country": "France", "capital": "Paris"},
                {"country": "Germany", "city": "Berlin"},
            ]},
        ]
        for settings in cases:
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                flashclick._load_learning_module("CustomQuestions", "test", settings)

    def test_custom_questions_support_multiple_fields_and_distinct_choices(self):
        module = flashclick._load_learning_module("CustomQuestions", "test", {
            "Question format": "{first} {last}?",
            "data": [
                {"first": "a", "last": "1", "result": "Alpha"},
                {"first": "b", "last": "2", "result": "alpha"},
                {"first": "c", "last": "3", "result": "Beta"},
                {"first": "d", "last": "4", "result": "Gamma"},
                {"first": "e", "last": "5", "result": "Delta"},
                {"first": "f", "last": "6", "result": "Epsilon"},
            ],
        })
        for _ in range(6):
            question = module.next_question()
            self.assertIn(question.prompt, {"a 1?", "b 2?", "c 3?", "d 4?", "e 5?", "f 6?"})
            self.assertEqual(len(question.choices), 4)
            self.assertEqual(len({choice.casefold() for choice in question.choices}), 4)
            self.assertIn(question.answer, question.choices)

    def test_explicit_answer_and_difficulty_control_trick_choices(self):
        settings = {
            "Question format": "Capital of {country}?",
            "answer": "{capital}",
            "trick_answers": "{otherCities}",
            "data": [
                {"country": "Germany", "capital": "Berlin"},
                {"country": "Italy", "capital": "Rome"},
                {"country": "Spain", "capital": "Madrid"},
                {"country": "Portugal", "capital": "Lisbon"},
                {"country": "France", "capital": "Paris",
                 "otherCities": ["Paris", "Lyon", "lyon", "Berlin"]},
            ],
        }
        for difficulty in ("low", "high"):
            with self.subTest(difficulty=difficulty), \
                    patch("modules.learning.custom_questions.random.shuffle"):
                module = flashclick._load_learning_module(
                    "CustomQuestions", "test", dict(settings, difficulty=difficulty)
                )
                question = module.next_question()
                self.assertEqual(question.prompt, "Capital of France?")
                self.assertEqual(question.answer, "Paris")
                self.assertEqual(len(question.choices), 4)
                self.assertEqual(len({choice.casefold() for choice in question.choices}), 4)
                if difficulty == "high":
                    self.assertTrue({"Lyon", "Berlin"}.issubset(question.choices))
                    self.assertEqual(len(set(question.choices) & {"Rome", "Madrid", "Lisbon"}), 1)
                else:
                    self.assertEqual(set(question.choices), {"Paris", "Rome", "Madrid", "Lisbon"})

    def test_high_difficulty_fills_choices_when_tricks_are_missing(self):
        settings = {
            "Question format": "Capital of {country}?",
            "answer": "{capital}",
            "trick_answers": "{otherCities}",
            "difficulty": "high",
            "data": [
                {"country": "France", "capital": "Paris"},
                {"country": "Germany", "capital": "Berlin"},
            ],
        }
        module = flashclick._load_learning_module("CustomQuestions", "test", settings)
        self.assertFalse(module.has_trick_answers)
        self.assertEqual(set(module.next_question().choices), {"Paris", "Berlin"})

    def test_high_difficulty_can_use_tricks_from_a_single_record(self):
        module = flashclick._load_learning_module("CustomQuestions", "test", {
            "Question format": "Capital of {country}?",
            "answer": "{capital}",
            "trick_answers": "{otherCities}",
            "difficulty": "high",
            "data": [{"country": "France", "capital": "Paris",
                      "otherCities": ["Paris", "Lyon", "Marseille", "Nice", "Lille"]}],
        })
        question = module.next_question()
        self.assertEqual(question.answer, "Paris")
        self.assertEqual(len(question.choices), 4)
        self.assertEqual(len(set(question.choices)), 4)
        self.assertTrue(set(question.choices).issubset(
            {"Paris", "Lyon", "Marseille", "Nice", "Lille"}
        ))

    def test_custom_questions_reject_invalid_answer_and_trick_configuration(self):
        settings = {
            "Question format": "Capital of {country}?",
            "answer": "{capital}",
            "trick_answers": "{otherCities}",
            "data": [{"country": "France", "capital": "Paris", "otherCities": ["Lyon"]}],
        }
        for change in (
            {"answer": None}, {"answer": "{missing}"}, {"trick_answers": "otherCities"},
            {"trick_answers": None}, {"difficulty": "medium"},
            {"data": [{"country": "France", "capital": "Paris", "otherCities": "Lyon"}]},
            {"data": [{"country": "France", "capital": "Paris", "otherCities": [""]}]},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                flashclick._load_learning_module("CustomQuestions", "test", dict(settings, **change))

    def test_custom_single_answer_supports_typed_but_not_multiple_choice(self):
        module = flashclick._load_learning_module("CustomQuestions", "test", {
            "Question format": "Capital of {country}?",
            "data": [{"country": "France", "capital": "Paris"}],
        })
        quiz = flashclick.LearningQuiz.__new__(flashclick.LearningQuiz)
        quiz.module = module
        quiz.style = "typed_answer"
        self.assertEqual(quiz._next_question().answer, "Paris")
        quiz.style = "multiple_choice"
        with self.assertRaisesRegex(ValueError, "at least two distinct answers"):
            quiz._next_question()

    def test_custom_question_typed_answer_accepts_text_and_ignores_case(self):
        quiz = flashclick.LearningQuiz.__new__(flashclick.LearningQuiz)
        quiz.style = "typed_answer"
        quiz.completed = False
        quiz.feedback = None
        quiz.timed_results = False
        quiz.score = 0
        quiz.answer_text = ""
        quiz.question = flashclick.LearningQuestion("Capital of France?", "Paris")
        for character in "paRix":
            quiz._handle_key(ord(character.lower()), character)
        quiz._handle_key(flashclick.pygame.K_BACKSPACE)
        quiz._handle_key(flashclick.pygame.K_s, "s")
        quiz._handle_key(flashclick.pygame.K_RETURN)
        self.assertTrue(quiz.feedback)
        self.assertEqual(quiz.score, 1)

        quiz.feedback = None
        quiz.answer_text = ""
        quiz.question = flashclick.LearningQuestion("Result?", "-12")
        for character in "-12":
            quiz._handle_key(ord(character), character)
        quiz._handle_key(flashclick.pygame.K_KP_ENTER)
        self.assertTrue(quiz.feedback)
        self.assertEqual(quiz.score, 2)

    def test_lesson_can_be_selected_by_relative_path_or_unique_name(self):
        relative = flashclick._select_learning_lesson("arithmetic/add")
        by_name = flashclick._select_learning_lesson("add.json")
        self.assertEqual(relative, by_name)
        self.assertTrue(relative.is_file())

    def test_ask_settings_prompt_for_question_count_and_style(self):
        with patch("builtins.input", return_value="") as prompt:
            self.assertEqual(flashclick._get_question_count("ASK"), 5)
        self.assertIn("default 5", prompt.call_args.args[0])
        with patch("builtins.input", side_effect=["0", "abc", "8"]):
            self.assertEqual(flashclick._get_question_count("ASK"), 8)
        with patch("builtins.input", return_value="1"):
            self.assertEqual(
                flashclick._get_question_style("ASK"), "multiple_choice"
            )

    def test_timed_results_prompt_defaults_to_yes_and_accepts_no(self):
        for answer, expected in (("", True), ("Y", True), ("yes", True),
                                 ("n", False), ("NO", False)):
            with self.subTest(answer=answer), patch("builtins.input", return_value=answer):
                self.assertEqual(flashclick._get_timed_results("ASK"), expected)
        with patch("builtins.input", side_effect=["maybe", "n"]) as prompt:
            self.assertFalse(flashclick._get_timed_results("ASK"))
            self.assertEqual(prompt.call_count, 2)
        self.assertTrue(flashclick._get_timed_results(True))
        self.assertFalse(flashclick._get_timed_results(False))
        with self.assertRaises(ValueError):
            flashclick._get_timed_results("no")

    def test_difficulty_prompt_defaults_to_low_and_accepts_high(self):
        for answer, expected in (("", "low"), ("1", "low"), ("LOW", "low"),
                                 ("2", "high"), ("High", "high")):
            with self.subTest(answer=answer), patch("builtins.input", return_value=answer):
                self.assertEqual(flashclick._get_difficulty("ASK"), expected)
        with patch("builtins.input", side_effect=["3", "2"]) as prompt:
            self.assertEqual(flashclick._get_difficulty("ASK"), "high")
            self.assertEqual(prompt.call_count, 2)

    def test_learning_mode_warns_and_passes_flash_settings_to_quiz(self):
        with patch("sys.argv", [
            "flashclick.py", "--learn", "arithmetic/add", "--hz", "60",
            "--sound", "low_click.wav", "--maximize"
        ]), patch("builtins.input", side_effect=["3", "1", "", "", "Y"]), \
                patch.object(flashclick, "LearningQuiz") as app, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            flashclick.main()

        self.assertIn("WARNING:", output.getvalue())
        self.assertIn("60 Hz", output.getvalue())
        self.assertEqual(app.call_args.kwargs["frequency"], 60)
        self.assertEqual(app.call_args.kwargs["duty_cycle"], 0.8)
        self.assertTrue(app.call_args.kwargs["sound_path"].endswith(
            "assets/sounds/low_click.wav"
        ))
        self.assertEqual(app.call_args.kwargs["question_count"], 3)
        self.assertEqual(app.call_args.kwargs["style"], "multiple_choice")
        self.assertTrue(app.call_args.kwargs["timed_results"])
        self.assertEqual(app.call_args.kwargs["module"].topic, "add")
        self.assertEqual(app.call_args.kwargs["module"].settings["difficulty"], "low")
        app.return_value.run.assert_called_once()
        app.return_value.cleanup.assert_called_once()

    def test_unspecified_mode_can_start_active_learning_at_ninety_percent_size(self):
        with patch("sys.argv", [
            "flashclick.py", "--hz", "60", "--sound", "low_click.wav"
        ]), patch("builtins.input", side_effect=["1", "1", "2", "1", "", "n", "Y"]), \
                patch.object(flashclick, "LearningQuiz") as app, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            flashclick.main()

        self.assertIn("Select mode:", output.getvalue())
        self.assertIn("Available learning lessons:", output.getvalue())
        self.assertEqual(app.call_args.kwargs["frequency"], 60)
        self.assertTrue(app.call_args.kwargs["maximize"])
        self.assertFalse(app.call_args.kwargs["timed_results"])
        self.assertEqual(app.call_args.kwargs["module"].topic, "add")
        app.return_value.run.assert_called_once()

    def test_learning_mode_rejects_image_only_options(self):
        for option in (("--image", "happy_face.svg"), ("--random-images",)):
            with self.subTest(option=option):
                with patch("sys.argv", [
                    "flashclick.py", "--learn", "arithmetic/add", *option
                ]), patch("sys.stderr", new_callable=io.StringIO):
                    with self.assertRaises(SystemExit) as exit_error:
                        flashclick.main()
                self.assertEqual(exit_error.exception.code, 2)

    def test_declining_learning_flash_warning_does_not_start_quiz(self):
        with patch("sys.argv", [
            "flashclick.py", "--learn", "arithmetic/add", "--hz", "60",
            "--sound", "click.wav", "--maximize"
        ]), patch("builtins.input", side_effect=["3", "1", "", "", "N"]), \
                patch.object(flashclick, "LearningQuiz") as app, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            flashclick.main()
        self.assertIn("WARNING:", output.getvalue())
        app.assert_not_called()

    def test_difficulty_argument_skips_prompt_and_reaches_plugin(self):
        lesson_path = Path(flashclick.__file__).parent / (
            "assets/learning/geography/usa_state_capitals.json"
        )
        config = flashclick._load_learning_config(lesson_path)
        config["module_settings"]["difficulty"] = "low"
        with patch("sys.argv", [
            "flashclick.py", "--learn", "geography/usa_state_capitals",
            "--difficulty", "high", "--hz", "60", "--sound", "click.wav", "--maximize"
        ]), patch("builtins.input", side_effect=["3", "1", "", "Y"]) as prompt, \
                patch.object(flashclick, "_load_learning_config", return_value=config), \
                patch.object(flashclick, "LearningQuiz") as app, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            flashclick.main()
        self.assertEqual(prompt.call_count, 4)
        self.assertEqual(app.call_args.kwargs["module"].difficulty, "high")
        self.assertIn("uses trick answers when available", output.getvalue())

    def test_difficulty_argument_requires_active_mode(self):
        with patch("sys.argv", [
            "flashclick.py", "--mode", "passive", "--difficulty", "high"
        ]), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit) as exit_error:
                flashclick.main()
        self.assertEqual(exit_error.exception.code, 2)
        self.assertIn("--difficulty requires active learning mode", errors.getvalue())

    def test_high_difficulty_notifies_when_no_tricks_are_available(self):
        with patch("sys.argv", [
            "flashclick.py", "--learn", "geography/europe_capitals",
            "--difficulty", "high", "--hz", "60", "--sound", "click.wav", "--maximize"
        ]), patch("builtins.input", side_effect=["3", "1", "", "N"]), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            flashclick.main()
        self.assertIn("No trick answers are available", output.getvalue())

    def test_timed_results_track_answers_and_exclude_feedback_from_averages(self):
        quiz = flashclick.LearningQuiz.__new__(flashclick.LearningQuiz)
        quiz.timed_results = True
        quiz.quiz_started_at = 100.0
        quiz.question_started_at = 100.0
        quiz.total_quiz_time = None
        quiz.correct_answer_time = 0.0
        quiz.wrong_answer_time = 0.0
        quiz.question_count = 3
        quiz.question_number = 1
        quiz.score = 0
        quiz.feedback = None
        quiz.completed = False
        quiz.question = flashclick.LearningQuestion("2 + 2?", "4")
        quiz._next_question = Mock(return_value=quiz.question)

        with patch("flashclick.time.monotonic", side_effect=[104, 110, 116, 120, 124]):
            quiz._submit_answer("4")
            quiz._advance()
            quiz._submit_answer("5")
            quiz._advance()
            quiz._submit_answer("4")
            quiz._advance()

        self.assertTrue(quiz.completed)
        self.assertEqual(quiz.total_quiz_time, 24)
        self.assertEqual(quiz.correct_answer_time / quiz.score, 4)
        self.assertEqual(quiz.wrong_answer_time / (quiz.question_count - quiz.score), 6)

        quiz.on_state = True
        quiz.screen = Mock()
        quiz.screen.get_height.return_value = 600
        quiz.title = "Quiz"
        quiz.description = ""
        quiz.title_font = quiz.body_font = quiz.small_font = None
        quiz._draw_centered = Mock()
        with patch("flashclick.pygame.display.flip"):
            quiz.render()
        text = [call.args[0] for call in quiz._draw_centered.call_args_list]
        self.assertIn("Total quiz time: 24.00 s", text)
        self.assertIn("Average correct: 4.00 s", text)
        self.assertIn("Average wrong: 6.00 s", text)

        quiz.score = 3
        quiz._draw_centered.reset_mock()
        with patch("flashclick.pygame.display.flip"):
            quiz.render()
        text = [call.args[0] for call in quiz._draw_centered.call_args_list]
        self.assertIn("Average wrong: N/A", text)

        quiz.score = 0
        quiz._draw_centered.reset_mock()
        with patch("flashclick.pygame.display.flip"):
            quiz.render()
        text = [call.args[0] for call in quiz._draw_centered.call_args_list]
        self.assertIn("Average correct: N/A", text)

        quiz.timed_results = False
        quiz._draw_centered.reset_mock()
        with patch("flashclick.pygame.display.flip"):
            quiz.render()
        text = [call.args[0] for call in quiz._draw_centered.call_args_list]
        self.assertFalse(any("time" in line.lower() or "average" in line.lower()
                             for line in text))

    def test_click_sound_plays_when_flash_returns_to_on_phase(self):
        class FakeSound:
            def __init__(self):
                self.play_count = 0

            def play(self):
                self.play_count += 1

        quiz = flashclick.LearningQuiz.__new__(flashclick.LearningQuiz)
        quiz.on_time = 0.8
        quiz.off_time = 0.2
        quiz.on_state = True
        quiz.state_start_time = 0.0
        quiz.click_sound = FakeSound()

        quiz._update_flash(0.81)
        self.assertFalse(quiz.on_state)
        self.assertEqual(quiz.click_sound.play_count, 0)
        quiz._update_flash(1.02)
        self.assertTrue(quiz.on_state)
        self.assertEqual(quiz.click_sound.play_count, 1)

    def test_learning_config_contains_a_math_plugin_and_settings(self):
        lesson_path = Path(flashclick.__file__).parent / (
            "assets/learning/arithmetic/add.json"
        )
        config = flashclick._load_learning_config(lesson_path)
        self.assertEqual(config["module_name"], "Math")
        self.assertEqual(config["module_settings"]["number_of_questions"], "ASK")
        self.assertEqual(config["module_settings"]["style"], "ASK")

    def test_percent_lesson_title_matches_its_topic(self):
        lesson_path = Path(flashclick.__file__).parent / (
            "assets/learning/arithmetic/percent.json"
        )
        config = flashclick._load_learning_config(lesson_path)
        self.assertEqual(config["title"], "Calculating Percentages")


if __name__ == "__main__":
    unittest.main()
