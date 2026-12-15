#!/usr/bin/env python3
"""
flashclick.py - Display a flashing image and play a clicking sound at a specified frequency.

Default: 40Hz flashing rate with a happy face SVG and click sound.

Created by Frank Font 2026

WARNING: Do not use this program if you or someone nearby is at risk of seizures.
"""

import argparse
import importlib
import json
import os
import random
import re
import sys
import time
import pygame
from pathlib import Path

from modules.learning.base import LearningModule, LearningQuestion


VERSION = "1.3.0"
DEFAULT_FREQUENCY = 40
DEFAULT_RANDOM_IMAGE_INTERVAL = 10  # Seconds between image changes in random image mode
IMAGE_EXTENSIONS = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".bmp")
LEARNING_STYLES = {
    "multiple_choice": "Multiple choice",
    "typed_answer": "Type an answer",
}


def _read_prompt(prompt):
    try:
        return input(prompt).strip()
    except EOFError as error:
        raise ValueError("Input is required to continue.") from error


def _list_learning_lessons():
    learning_dir = Path(__file__).parent / "assets" / "learning"
    return learning_dir, sorted(learning_dir.rglob("*.json"))


def _select_learning_lesson(lesson_name):
    learning_dir, lesson_paths = _list_learning_lessons()
    if not lesson_paths:
        raise ValueError("No learning lessons were found in assets/learning/.")

    if lesson_name is None or lesson_name == "":
        print("\nAvailable learning lessons:")
        for index, path in enumerate(lesson_paths, 1):
            print("  {}. {}".format(index, path.relative_to(learning_dir).as_posix()))
        while True:
            choice = _read_prompt("Select lesson (1-{}): ".format(len(lesson_paths)))
            try:
                choice_index = int(choice) - 1
            except ValueError:
                print("Please enter a lesson number.")
                continue
            if 0 <= choice_index < len(lesson_paths):
                return lesson_paths[choice_index]
            print("Please enter a number between 1 and {}.".format(len(lesson_paths)))

    requested = str(lesson_name).replace("\\", "/")
    if requested.startswith("./"):
        requested = requested[2:]
    if requested.startswith("assets/learning/"):
        requested = requested[len("assets/learning/"):]
    if requested.endswith(".json"):
        requested_without_suffix = requested[:-5]
    else:
        requested_without_suffix = requested

    matches = []
    for path in lesson_paths:
        relative = path.relative_to(learning_dir).as_posix()
        if requested in (relative, path.name) or requested_without_suffix in (
                relative[:-5], path.stem):
            matches.append(path)

    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(
            "Lesson name {!r} is ambiguous; use a path relative to assets/learning/."
            .format(lesson_name)
        )
    raise ValueError(
        "Learning lesson {!r} was not found under assets/learning/."
        .format(lesson_name)
    )


def _load_learning_config(lesson_path):
    with lesson_path.open(encoding="utf-8") as lesson_file:
        config = json.load(lesson_file)
    if not isinstance(config, dict):
        raise ValueError("A learning lesson must contain a JSON object.")

    setup = config.get("setup")
    if not isinstance(setup, dict):
        raise ValueError("Learning lesson {!r} is missing its setup object.".format(lesson_path))
    module_name = setup.get("module")
    if not isinstance(module_name, str) or not module_name.isidentifier():
        raise ValueError("The lesson setup must name a valid learning module class.")
    module_settings = setup.get("setup", {})
    if not isinstance(module_settings, dict):
        raise ValueError("The lesson module setup must be a JSON object.")

    return {
        "title": str(config.get("Title", lesson_path.stem)),
        "description": str(config.get("Description", "")),
        "module_name": module_name,
        "module_settings": module_settings,
    }


def _get_question_count(value):
    if isinstance(value, str) and value.upper() == "ASK":
        while True:
            answer = _read_prompt("Number of questions (default 5): ")
            if not answer:
                return 5
            try:
                count = int(answer)
            except ValueError:
                print("Please enter a positive whole number.")
                continue
            if count > 0:
                return count
            print("Please enter a positive whole number.")

    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    if isinstance(value, str) and value.isdigit() and int(value) > 0:
        return int(value)
    raise ValueError("number_of_questions must be a positive integer or 'ASK'.")


def _get_question_style(value):
    if isinstance(value, str) and value.upper() == "ASK":
        print("\nQuestion style:")
        print("  1. Multiple choice")
        print("  2. Type an answer")
        while True:
            choice = _read_prompt("Select question style (1-2): ")
            if choice == "1":
                return "multiple_choice"
            if choice == "2":
                return "typed_answer"
            print("Please enter 1 or 2.")

    if not isinstance(value, str):
        raise ValueError("style must be 'multiple_choice', 'typed_answer', or 'ASK'.")
    normalized = value.strip().lower().replace(" ", "_")
    if normalized not in LEARNING_STYLES:
        raise ValueError(
            "Unsupported learning style {!r}; use multiple_choice, typed_answer, or ASK."
            .format(value)
        )
    return normalized


def _get_difficulty(value):
    if isinstance(value, str) and value.upper() == "ASK":
        print("\nDifficulty:")
        print("  1. Low (default)")
        print("  2. High")
        while True:
            choice = _read_prompt("Select difficulty (1-2, default 1): ").lower()
            if choice in ("", "1", "low"):
                return "low"
            if choice in ("2", "high"):
                return "high"
            print("Please enter 1 for low or 2 for high.")
    if isinstance(value, str) and value.lower() in ("low", "high"):
        return value.lower()
    raise ValueError("difficulty must be 'low', 'high', or 'ASK'.")


def _get_timed_results(value):
    if isinstance(value, str) and value.upper() == "ASK":
        while True:
            answer = _read_prompt("Show timed results? [Y/n]: ").lower()
            if answer in ("", "y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
            print("Please enter Y or N.")
    if isinstance(value, bool):
        return value
    raise ValueError("timed_results must be true, false, or 'ASK'.")


def _module_file_name(class_name):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", class_name).lower()


def _load_learning_module(module_name, topic, settings):
    module_file_name = _module_file_name(module_name)
    plugin_module = importlib.import_module(
        "modules.learning.{}".format(module_file_name)
    )
    plugin_class = getattr(plugin_module, module_name, None)
    if (not isinstance(plugin_class, type)
            or not issubclass(plugin_class, LearningModule)):
        raise ValueError(
            "Plugin {}.py must define {} as a LearningModule subclass."
            .format(module_file_name, module_name)
        )
    return plugin_class(topic=topic, settings=settings)


class LearningQuiz:
    def __init__(self, title, description, module, question_count, style,
                 frequency=DEFAULT_FREQUENCY, duty_cycle=0.8, sound_path=None,
                 duration=None, fullscreen=False, maximize=False, timed_results=True):
        self.title = title
        self.description = description
        self.module = module
        self.question_count = question_count
        self.style = style
        self.timed_results = timed_results
        self.frequency = frequency
        self.duty_cycle = duty_cycle
        self.duration = duration
        self.question_number = 1
        self.score = 0
        self.feedback = None
        self.answer_text = ""
        self.completed = False
        self.quiz_started_at = None
        self.question_started_at = None
        self.total_quiz_time = None
        self.correct_answer_time = 0.0
        self.wrong_answer_time = 0.0
        self.question = self._next_question()

        pygame.mixer.init()
        if sound_path is None:
            sound_path = FlashClick._get_default_sound()
        else:
            sound_path = FlashClick._resolve_asset_path(sound_path, "sounds")
        if not os.path.exists(sound_path):
            raise ValueError("Click sound not found at {}".format(sound_path))
        try:
            self.click_sound = pygame.mixer.Sound(sound_path)
        except pygame.error as error:
            raise ValueError("Could not load click sound: {}".format(error))

        os.environ["SDL_RENDER_VSYNC"] = "1"
        pygame.display.init()
        pygame.font.init()
        flags = pygame.HWSURFACE if hasattr(pygame, "HWSURFACE") else 0
        if fullscreen:
            self.screen = pygame.display.set_mode((0, 0), flags | pygame.FULLSCREEN)
        elif maximize:
            info = pygame.display.Info()
            size = (int(info.current_w * 0.9), int(info.current_h * 0.9))
            self.screen = pygame.display.set_mode(size, flags | pygame.RESIZABLE)
        else:
            self.screen = pygame.display.set_mode((800, 600), flags | pygame.RESIZABLE)
        pygame.display.set_caption("FlashClick Learning - {}".format(title))
        pygame.display.set_allow_screensaver(False)

        self.title_font = pygame.font.Font(None, 44)
        self.question_font = pygame.font.Font(None, 56)
        self.body_font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 26)
        self.clock = pygame.time.Clock()
        self.cycle_time = 1.0 / frequency
        self.on_time = self.cycle_time * duty_cycle
        self.off_time = self.cycle_time * (1.0 - duty_cycle)
        self.on_state = True
        self.start_time = pygame.time.get_ticks() / 1000.0
        self.state_start_time = self.start_time

    def _next_question(self):
        question = self.module.next_question()
        if not isinstance(question, LearningQuestion):
            raise TypeError("Learning modules must return a LearningQuestion.")
        if not question.prompt.strip() or not question.answer.strip():
            raise ValueError("Learning questions need a prompt and an answer.")
        if self.style == "multiple_choice":
            if (len(question.choices) < 2 or len(question.choices) > 4
                    or question.answer not in question.choices):
                raise ValueError(
                    "Multiple-choice questions need two to four choices, including the answer. "
                    "CustomQuestions lessons require at least two distinct answers."
                )
        return question

    def _submit_answer(self, answer):
        correct = answer.strip().casefold() == self.question.answer.strip().casefold()
        if self.timed_results:
            now = time.monotonic()
            elapsed = now - self.question_started_at
            if correct:
                self.correct_answer_time += elapsed
            else:
                self.wrong_answer_time += elapsed
            if self.question_number == self.question_count:
                self.total_quiz_time = now - self.quiz_started_at
        if correct:
            self.score += 1
        self.feedback = correct

    def _advance(self):
        if self.question_number >= self.question_count:
            self.completed = True
            return
        self.question_number += 1
        self.answer_text = ""
        self.feedback = None
        self.question = self._next_question()
        if self.timed_results:
            self.question_started_at = time.monotonic()

    def _handle_key(self, key, text=""):
        if key == pygame.K_ESCAPE:
            return False
        if self.completed:
            return True
        if self.feedback is not None:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self._advance()
            return True

        if self.style == "multiple_choice":
            choice_keys = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)
            keypad_keys = (pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4)
            keys = choice_keys + keypad_keys
            if key in keys:
                choice_index = keys.index(key) % 4
                if choice_index < len(self.question.choices):
                    self._submit_answer(self.question.choices[choice_index])
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.answer_text.strip():
                self._submit_answer(self.answer_text)
        elif key == pygame.K_BACKSPACE:
            self.answer_text = self.answer_text[:-1]
        elif text and text.isprintable():
            self.answer_text += text
        return True

    def run(self):
        if self.timed_results:
            self.quiz_started_at = time.monotonic()
            self.question_started_at = self.quiz_started_at
        running = True
        while running:
            current_time = pygame.time.get_ticks() / 1000.0
            elapsed_total = current_time - self.start_time
            if self.duration and elapsed_total > self.duration:
                break

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self._handle_key(event.key, getattr(event, "unicode", ""))
                elif event.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
            self._update_flash(current_time)
            self.render()
            self.clock.tick(self.frequency * 2)

    def _update_flash(self, current_time):
        elapsed_in_phase = current_time - self.state_start_time
        phase_duration = self.on_time if self.on_state else self.off_time
        if elapsed_in_phase >= phase_duration:
            self.on_state = not self.on_state
            self.state_start_time = current_time
            if self.on_state:
                self.click_sound.play()

    def _draw_centered(self, text, font, color, y):
        rendered = font.render(text, True, color)
        rect = rendered.get_rect(center=(self.screen.get_width() // 2, y))
        self.screen.blit(rendered, rect)

    def render(self):
        if not self.on_state:
            self.screen.fill((0, 0, 0))
            pygame.display.flip()
            return

        self.screen.fill((17, 17, 17))
        self._draw_centered(self.title, self.title_font, (255, 255, 255), 48)
        if self.description:
            self._draw_centered(self.description, self.small_font, (190, 190, 190), 82)

        if self.completed:
            center_y = self.screen.get_height() // 2
            self._draw_centered(
                "Quiz complete: {} out of {} correct".format(self.score, self.question_count),
                self.body_font, (255, 230, 0), center_y - 60 if self.timed_results else center_y
            )
            if self.timed_results:
                wrong_count = self.question_count - self.score
                correct_average = (
                    "{:.2f} s".format(self.correct_answer_time / self.score)
                    if self.score else "N/A"
                )
                wrong_average = (
                    "{:.2f} s".format(self.wrong_answer_time / wrong_count)
                    if wrong_count else "N/A"
                )
                for index, text in enumerate((
                    "Total quiz time: {:.2f} s".format(self.total_quiz_time),
                    "Average correct: {}".format(correct_average),
                    "Average wrong: {}".format(wrong_average),
                )):
                    self._draw_centered(
                        text, self.small_font, (220, 220, 220), center_y - 15 + index * 36
                    )
            self._draw_centered(
                "Press ESC or close the window to exit.",
                self.small_font, (220, 220, 220), center_y + (105 if self.timed_results else 54)
            )
        else:
            self._draw_centered(
                "Question {} of {}".format(self.question_number, self.question_count),
                self.small_font, (0, 200, 83), 135
            )
            self._draw_centered(
                self.question.prompt, self.question_font, (255, 255, 255), 225
            )

            if self.feedback is None and self.style == "multiple_choice":
                for index, choice in enumerate(self.question.choices[:4]):
                    self._draw_centered(
                        "{}. {}".format(index + 1, choice),
                        self.body_font, (255, 255, 255), 310 + index * 52
                    )
                instruction = "Press 1-{} to answer. ESC to quit.".format(
                    min(len(self.question.choices), 4)
                )
            elif self.feedback is None:
                self._draw_centered(
                    "Your answer: {}".format(self.answer_text),
                    self.body_font, (255, 255, 255), 330
                )
                instruction = "Type your answer and press ENTER. ESC to quit."
            else:
                if self.feedback:
                    message = "Correct!"
                    color = (0, 220, 100)
                else:
                    message = "Not quite. The answer is {}.".format(self.question.answer)
                    color = (255, 110, 110)
                self._draw_centered(message, self.body_font, color, 330)
                if self.question.explanation:
                    self._draw_centered(
                        self.question.explanation, self.small_font,
                        (210, 210, 210), 375
                    )
                instruction = "Press ENTER to continue."
            self._draw_centered(
                instruction, self.small_font, (190, 190, 190),
                self.screen.get_height() - 42
            )

        pygame.display.flip()

    def cleanup(self):
        pygame.quit()


class FlashClick:
    def __init__(self, frequency=40, image_path=None, sound_path=None, fullscreen=False, maximize=False, duration=None, duty_cycle=0.8, random_images=False, random_interval=DEFAULT_RANDOM_IMAGE_INTERVAL, random_folder=None):
        """
        Initialize FlashClick application.
        
        Args:
            frequency: Flashing frequency in Hz (default: 40)
            image_path: Path to SVG or image file (or just filename for assets/images/)
            sound_path: Path to audio file (or just filename for assets/sounds/)
            fullscreen: Whether to run in fullscreen mode
            maximize: Whether to maximize window (ignored if fullscreen=True)
            duration: Duration in seconds (None = infinite)
            duty_cycle: Fraction of time image is on (0-1, default: 0.8 = 80%)
            random_images: Switch to a random image from assets/images/ periodically
            random_interval: Seconds between random image switches (default: 10)
            random_folder: Limit random mode to this subfolder of assets/images/ (default: all folders)
        """
        self.frequency = frequency
        self.fullscreen = fullscreen
        self.maximize = maximize and not fullscreen  # Maximize ignored in fullscreen
        self.duration = duration
        self.duty_cycle = max(0.01, min(0.99, duty_cycle))  # Clamp to 1-99%
        
        self.random_images = random_images
        self.random_interval = random_interval
        self.image_paths = []
        self.image_surfaces = {}
        
        # Resolve image path with smart defaults
        if random_images:
            self.image_paths = self._get_image_files(random_folder)
            if not self.image_paths:
                print(f"Error: No image files found in assets/images/{random_folder or ''}")
                sys.exit(1)
            self.image_path = random.choice(self.image_paths)
        elif image_path:
            self.image_path = self._resolve_asset_path(image_path, "images")
        else:
            self.image_path = self._get_default_image()
        
        # Resolve sound path with smart defaults
        if sound_path:
            self.sound_path = self._resolve_asset_path(sound_path, "sounds")
        else:
            self.sound_path = self._get_default_sound()
        
        # Initialize Pygame
        pygame.mixer.init()
        pygame.display.init()
        
        # Load sound
        self.click_sound = self._load_sound()
        
        # Setup display first (needed for image scaling)
        self.setup_display()
        
        # Load and pre-render image(s)
        self._prescale_images()
        
        # Timing
        self.clock = pygame.time.Clock()
        self.cycle_time = 1.0 / frequency
        self.on_time = self.cycle_time * self.duty_cycle
        self.off_time = self.cycle_time * (1.0 - self.duty_cycle)
        self.on_state = True
        self.state_start_time = 0
        self.start_time = pygame.time.get_ticks() / 1000.0
        self.last_image_switch_time = self.start_time
    
    def _get_image_files(self, folder=None):
        """Get supported image files under assets/images, optionally limited to one subfolder."""
        images_dir = Path(__file__).parent / "assets" / "images"
        if folder:
            images_dir = images_dir / folder
        return [str(f) for f in sorted(images_dir.rglob("*"))
                if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS]
    
    def _prescale_images(self):
        """Pre-render the current image, or every image in random mode, so switching is instant."""
        if self.random_images:
            self.image_surfaces = {p: self._load_and_prescale_image(p) for p in self.image_paths}
            self.image_surface = self.image_surfaces[self.image_path]
        else:
            self.image_surface = self._load_and_prescale_image(self.image_path)
    
    def _switch_to_random_image(self):
        """Switch to a randomly chosen image different from the current one (when possible)."""
        candidates = [p for p in self.image_paths if p != self.image_path] or self.image_paths
        self.image_path = random.choice(candidates)
        self.image_surface = self.image_surfaces[self.image_path]
        
    @staticmethod
    def _resolve_asset_path(filename, subdirectory):
        """
        Resolve asset path with smart defaults.
        
        If filename is just a name (no path), assumes assets/subdirectory/filename.
        If filename is a full path, uses it as-is.
        """
        path = Path(filename)
        
        # If it's already an absolute or relative path with directories, use as-is
        if len(path.parts) > 1:
            # Allow "folder/file" relative to the assets subdirectory
            in_assets = Path(__file__).parent / "assets" / subdirectory / path
            if not path.is_absolute() and not path.exists() and in_assets.exists():
                return str(in_assets)
            return str(filename)
        
        # Otherwise, assume it's in assets/subdirectory/
        assets_dir = Path(__file__).parent / "assets" / subdirectory
        direct = assets_dir / filename
        if not direct.exists():
            # Bare name: look inside subfolders (first match in sorted order)
            matches = sorted(assets_dir.rglob(path.name))
            if matches:
                return str(matches[0])
        return str(direct)
    
    def _get_svg_files(self):
        """Get list of SVG files in assets/images directory."""
        images_dir = Path(__file__).parent / "assets" / "images"
        svg_files = sorted(images_dir.rglob("*.svg"))
        return [str(f) for f in svg_files]
    
    def _prompt_for_svg(self):
        """Prompt user to select an SVG if multiple are available."""
        images_dir = Path(__file__).parent / "assets" / "images"
        svg_files = self._get_svg_files()
        
        if not svg_files:
            print("Error: No SVG files found in assets/images/")
            sys.exit(1)
        
        if len(svg_files) == 1:
            return svg_files[0]
        
        # Multiple SVGs available - prompt user
        print("\nMultiple SVG images available:")
        for i, svg_path in enumerate(svg_files, 1):
            svg_name = Path(svg_path).relative_to(images_dir).as_posix()
            print(f"  {i}. {svg_name}")
        
        while True:
            try:
                choice = input(f"\nSelect image (1-{len(svg_files)}): ").strip()
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(svg_files):
                    return svg_files[choice_idx]
                else:
                    print(f"Please enter a number between 1 and {len(svg_files)}")
            except ValueError:
                print(f"Please enter a valid number between 1 and {len(svg_files)}")
    
    def _get_default_image(self):
        """Get path to default or user-selected SVG."""
        default_path = str(Path(__file__).parent / "assets" / "images" / "misc" / "happy_face.svg")
        
        # Check if default exists
        if os.path.exists(default_path):
            return default_path
        
        # Fallback to prompting user
        return self._prompt_for_svg()
    
    @staticmethod
    def _get_wav_files():
        """Get list of WAV files in assets/sounds directory."""
        sounds_dir = Path(__file__).parent / "assets" / "sounds"
        wav_files = sorted(sounds_dir.glob("*.wav"))
        return [str(f) for f in wav_files]
    
    @staticmethod
    def _prompt_for_sound():
        """Prompt user to select a sound if multiple are available."""
        wav_files = FlashClick._get_wav_files()
        
        if not wav_files:
            print("Error: No WAV files found in assets/sounds/")
            sys.exit(1)
        
        if len(wav_files) == 1:
            return wav_files[0]
        
        # Multiple WAVs available - prompt user
        print("\nMultiple sound files available:")
        for i, wav_path in enumerate(wav_files, 1):
            wav_name = Path(wav_path).name
            print(f"  {i}. {wav_name}")
        
        while True:
            try:
                choice = input(f"\nSelect sound (1-{len(wav_files)}): ").strip()
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(wav_files):
                    return wav_files[choice_idx]
                else:
                    print(f"Please enter a number between 1 and {len(wav_files)}")
            except ValueError:
                print(f"Please enter a valid number between 1 and {len(wav_files)}")
    
    @staticmethod
    def _get_default_sound():
        """Get path to default or user-selected sound."""
        default_path = str(Path(__file__).parent / "assets" / "sounds" / "click.wav")
        
        # Check if default exists
        if os.path.exists(default_path):
            return default_path
        
        # Fallback to prompting user
        return FlashClick._prompt_for_sound()
    
    def _load_sound(self):
        """Load click sound from file."""
        sound_path = self.sound_path
        
        if not os.path.exists(sound_path):
            print(f"Error: Click sound not found at {sound_path}")
            print("Run 'python generate_assets.py' to create assets.")
            sys.exit(1)
        
        try:
            sound = pygame.mixer.Sound(sound_path)
            return sound
        except pygame.error as e:
            print(f"Error loading sound: {e}")
            sys.exit(1)
    
    def _load_and_prescale_image(self, image_path):
        """Load image and pre-render to surface at display size for clean rendering."""
        if not os.path.exists(image_path):
            print(f"Error: Image file not found at {image_path}")
            sys.exit(1)
        
        try:
            # Get screen dimensions for scaling
            screen_rect = self.screen.get_rect()
            screen_width, screen_height = screen_rect.width, screen_rect.height
            
            # Calculate available space (50px margins)
            max_width = screen_width - 100
            max_height = screen_height - 100
            
            # Load image (SVG or raster)
            if image_path.lower().endswith('.svg'):
                raw_image = self._load_svg_at_size(image_path, max_width, max_height)
                img_width, img_height = raw_image.get_size()
                # SVG already scaled to fit, so use it directly
                scaled_image = raw_image
            else:
                # For raster images (PNG, JPEG, etc.)
                raw_image = pygame.image.load(image_path)
                img_width, img_height = raw_image.get_size()
                
                # Calculate scaling to maintain aspect ratio
                scale_x = max_width / img_width if img_width > 0 else 1
                scale_y = max_height / img_height if img_height > 0 else 1
                scale = min(scale_x, scale_y)
                
                # Scale the image
                new_width = int(img_width * scale)
                new_height = int(img_height * scale)
                scaled_image = pygame.transform.scale(raw_image, (new_width, new_height))
            
            # Create a cached surface for the image (this is what we'll blit every frame)
            # Pre-rendering once ensures no resampling artifacts between frames
            cached_surface = pygame.Surface(scaled_image.get_size(), pygame.SRCALPHA)
            cached_surface.blit(scaled_image, (0, 0))
            
            return cached_surface
            
        except pygame.error as e:
            print(f"Error loading image: {e}")
            sys.exit(1)
    
    def _load_svg_at_size(self, image_path, max_width, max_height):
        """Load SVG and scale using high-quality multi-pass filtering for smooth rendering."""
        try:
            # Load SVG (pygame will handle basic SVG rendering)
            raw_image = pygame.image.load(image_path)
            img_width, img_height = raw_image.get_size()
            
            # Calculate scale to fit in available space while maintaining aspect ratio
            scale_x = max_width / img_width if img_width > 0 else 1
            scale_y = max_height / img_height if img_height > 0 else 1
            scale = min(scale_x, scale_y)
            
            # For SVG, use smooth_scale with high-quality upscaling strategy
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            if scale > 1.0:
                # Upscaling: multi-pass strategy for best quality
                # Stage 1: Scale to 4x target size for maximum quality
                # This preserves maximum detail before downsampling
                try:
                    large = pygame.transform.smoothscale(raw_image, (new_width * 4, new_height * 4))
                    # Stage 2: Scale back down to 2x target size
                    medium = pygame.transform.smoothscale(large, (new_width * 2, new_height * 2))
                    # Stage 3: Final scale to target size
                    scaled_image = pygame.transform.smoothscale(medium, (new_width, new_height))
                except:
                    # Fallback to simpler upscaling
                    try:
                        large = pygame.transform.smoothscale(raw_image, (new_width * 2, new_height * 2))
                        scaled_image = pygame.transform.smoothscale(large, (new_width, new_height))
                    except:
                        # Last resort: direct smoothscale
                        scaled_image = pygame.transform.smoothscale(raw_image, (new_width, new_height))
            else:
                # Downscaling: use smoothscale
                scaled_image = pygame.transform.smoothscale(raw_image, (new_width, new_height))
            
            # Create a cached surface
            cached_surface = pygame.Surface(scaled_image.get_size(), pygame.SRCALPHA)
            cached_surface.blit(scaled_image, (0, 0))
            
            return cached_surface
            
        except pygame.error as e:
            print(f"Error loading SVG: {e}")
            sys.exit(1)
    
    def setup_display(self):
        """Setup pygame display window with VSync and optimal rendering settings."""
        import os
        
        # Set SDL hints for VSync BEFORE display initialization
        # This enables vertical sync for smooth raster-synchronized rendering
        os.environ['SDL_RENDER_VSYNC'] = '1'
        
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        
        # Enable double buffering for smooth rendering
        # Double buffer: prevents partially-rendered frames from being visible
        flags |= pygame.DOUBLEBUF
        
        # Try to enable hardware acceleration if available
        if hasattr(pygame, 'HWSURFACE'):
            flags |= pygame.HWSURFACE
        
        # For fullscreen, use screen resolution; otherwise use standard size or maximize
        if self.fullscreen:
            info = pygame.display.get_surface() or pygame.display.set_mode((1, 1))
            self.screen = pygame.display.set_mode((0, 0), flags)
        else:
            # Create window with standard size or maximized - both are resizable
            if self.maximize:
                # Get monitor resolution and use a large window size
                info = pygame.display.Info()
                # Use 90% of screen to leave some margin
                window_width = int(info.current_w * 0.9)
                window_height = int(info.current_h * 0.9)
                self.screen = pygame.display.set_mode((window_width, window_height), flags | pygame.RESIZABLE)
            else:
                # Default window size: 800x600 (but make it resizable so user can scale)
                self.screen = pygame.display.set_mode((800, 600), flags | pygame.RESIZABLE)
            
            # Allow VIDEORESIZE events for window scaling
            pygame.event.set_allowed([pygame.VIDEORESIZE, pygame.KEYDOWN, pygame.QUIT])
        
        pygame.display.set_caption("FlashClick")
        
        # Disable screensaver during stimulus delivery
        pygame.display.set_allow_screensaver(False)
    
    def run(self):
        """Main event loop."""
        running = True
        
        while running:
            current_time = pygame.time.get_ticks() / 1000.0
            elapsed_total = current_time - self.start_time
            
            # Check duration
            if self.duration and elapsed_total >= self.duration:
                running = False
                break
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                elif event.type == pygame.VIDEORESIZE:
                    # Window was resized - update display to new size and rescale image
                    new_size = event.size
                    self.screen = pygame.display.set_mode(new_size, pygame.RESIZABLE)
                    self._prescale_images()
            
            # Switch to a new random image at each interval
            if self.random_images and current_time - self.last_image_switch_time >= self.random_interval:
                self._switch_to_random_image()
                self.last_image_switch_time = current_time
            
            # Timing logic - use variable duty cycle
            elapsed_in_cycle = current_time - self.state_start_time
            
            # Check if we need to toggle state based on duty cycle
            current_phase_duration = self.on_time if self.on_state else self.off_time
            
            if elapsed_in_cycle >= current_phase_duration:
                self.on_state = not self.on_state
                self.state_start_time = current_time
                
                # Play sound when turning on
                if self.on_state:
                    self.click_sound.play()
            
            # Render
            self.render()
            
            # Maintain frequency
            self.clock.tick(self.frequency * 2)  # Tick faster for smooth state transitions
    
    def render(self):
        """Render the display with optimized flipping strategy."""
        self.screen.fill((0, 0, 0))
        
        if self.on_state:
            # Draw pre-rendered image centered on screen (no resampling)
            screen_rect = self.screen.get_rect()
            img_rect = self.image_surface.get_rect(center=screen_rect.center)
            self.screen.blit(self.image_surface, img_rect)
        
        # Use flip() for full-screen updates (better with VSync than update())
        pygame.display.flip()
    
    def cleanup(self):
        """Cleanup pygame."""
        pygame.quit()


def _get_learning_frequency(frequency):
    if frequency is None:
        while True:
            choice = _read_prompt(
                "Enter frequency in Hz (1-240, default {}): ".format(DEFAULT_FREQUENCY)
            )
            if not choice:
                frequency = DEFAULT_FREQUENCY
                break
            try:
                frequency = int(choice)
            except ValueError:
                print("Please enter a whole number between 1 and 240.")
                continue
            if 1 <= frequency <= 240:
                break
            print("Please enter a frequency between 1 and 240 Hz.")
    if frequency < 1 or frequency > 240:
        raise ValueError("Frequency must be between 1 and 240 Hz (got {}).".format(frequency))
    return frequency


def _get_mode(mode):
    if mode is not None:
        return mode

    print("\nSelect mode:")
    print("  1. Active learning session")
    print("  2. Passive FlashClick (images and sound)")
    while True:
        choice = _read_prompt("Choose active or passive (1-2): ").lower()
        if choice in ("1", "active"):
            return "active"
        if choice in ("2", "passive"):
            return "passive"
        print("Please enter 1 for active or 2 for passive.")


def _prompt_passive_duration():
    print("\nSession duration:")
    print("  1. 5 minutes")
    print("  2. 10 minutes")
    print("  3. 15 minutes (default)")
    print("  4. 30 minutes")
    print("  5. 60 minutes")
    print("  6. FOREVER")
    durations = {"1": 300, "2": 600, "3": 900, "4": 1800, "5": 3600, "6": None}
    while True:
        choice = _read_prompt("Select duration (1-6, default 3): ")
        if not choice:
            choice = "3"
        if choice in durations:
            return durations[choice]
        print("Please enter a number between 1 and 6.")


def _run_learning(args, parser):
    conflicting_options = []
    if args.image:
        conflicting_options.append("--image")
    if args.random_images:
        conflicting_options.append("--random-images")
    if args.random_interval is not None:
        conflicting_options.append("--random-interval")
    if conflicting_options:
        parser.error(
            "Active learning mode cannot be combined with image options: {}"
            .format(", ".join(conflicting_options))
        )

    try:
        lesson_path = _select_learning_lesson(args.learn)
        config = _load_learning_config(lesson_path)
        settings = config["module_settings"]
        question_count = _get_question_count(settings.get("number_of_questions", "ASK"))
        style = _get_question_style(settings.get("style", "ASK"))
        difficulty = _get_difficulty(
            args.difficulty if args.difficulty is not None else settings.get("difficulty", "ASK")
        )
        timed_results = _get_timed_results(settings.get("timed_results", "ASK"))
        module = _load_learning_module(
            config["module_name"], lesson_path.stem, dict(settings, difficulty=difficulty)
        )
        if config["module_name"] == "CustomQuestions" and style == "multiple_choice":
            if difficulty == "high" and not module.has_trick_answers:
                print("No trick answers are available; using other answers as choices.")
            elif difficulty == "high":
                print("High difficulty uses trick answers when available; other answers fill remaining choices.")
        elif difficulty == "high":
            print("High difficulty currently affects CustomQuestions multiple-choice answers only.")
        frequency = _get_learning_frequency(args.hz)
        duty_cycle = 0.8 if args.duty_cycle is None else args.duty_cycle
        if not 0.01 <= duty_cycle <= 0.99:
            raise ValueError(
                "Duty cycle must be between 0.01 and 0.99 (got {})."
                .format(duty_cycle)
            )
        print(
            "\nWARNING: This program flashes learning questions and plays sounds "
            "at {} Hz.".format(frequency)
        )
        print("Do not use it if you or someone nearby is at risk of seizures.")
        confirmation = _read_prompt(
            "Press Y and Enter to acknowledge and continue; any other response exits: "
        )
        if confirmation.lower() != "y":
            print("Exiting without starting FlashClick.")
            return

        sound_path = (FlashClick._resolve_asset_path(args.sound, "sounds")
                      if args.sound else FlashClick._prompt_for_sound())
        fullscreen = args.fullscreen
        maximize = args.maximize or not fullscreen

        app = LearningQuiz(
            title=config["title"],
            description=config["description"],
            module=module,
            question_count=question_count,
            style=style,
            frequency=frequency,
            duty_cycle=duty_cycle,
            sound_path=sound_path,
            duration=args.duration,
            fullscreen=fullscreen,
            maximize=maximize,
            timed_results=timed_results,
        )
    except (AttributeError, ImportError, OSError, TypeError, ValueError) as error:
        parser.error("Could not start learning mode: {}".format(error))

    print("\nStarting learning lesson: {}".format(config["title"]))
    try:
        app.run()
    finally:
        app.cleanup()


def main():
    print(f"flashclick.py version {VERSION}")
    parser = argparse.ArgumentParser(
        description="Flash an image and play a clicking sound, or run a learning quiz."
    )
    parser.add_argument(
        "-l", "--learn",
        nargs="?",
        const="",
        help="Start active mode, optionally selecting a lesson (e.g. arithmetic/add)"
    )
    parser.add_argument(
        "--mode",
        choices=("active", "passive"),
        help="Select active learning or passive FlashClick mode (prompted if omitted)"
    )
    parser.add_argument(
        "--difficulty",
        choices=("low", "high"),
        help="Learning quiz difficulty (prompted if omitted; default: low)"
    )
    parser.add_argument(
        "-f", "--hz",
        type=int,
        help=f"Frequency in Hz (prompted if omitted, default: {DEFAULT_FREQUENCY})"
    )
    parser.add_argument(
        "-i", "--image",
        type=str,
        help="Path to SVG or image file (or just filename for assets/images/)"
    )
    parser.add_argument(
        "-r", "--random-images",
        action="store_true",
        help="Switch to a random image from assets/images/ periodically (cannot be combined with --image)"
    )
    parser.add_argument(
        "-ri", "--random-interval",
        type=float,
        help=f"Seconds between random image switches (requires --random-images, default: {DEFAULT_RANDOM_IMAGE_INTERVAL})"
    )
    parser.add_argument(
        "-s", "--sound",
        type=str,
        help="Path to audio file (or just filename for assets/sounds/)"
    )
    parser.add_argument(
        "-fs", "--fullscreen",
        action="store_true",
        help="Run in fullscreen mode"
    )
    parser.add_argument(
        "-m", "--maximize",
        action="store_true",
        help="Maximize window (ignored if fullscreen is enabled)"
    )
    parser.add_argument(
        "-d", "--duration",
        type=float,
        help="Duration in seconds (passive mode prompts if omitted)"
    )
    parser.add_argument(
        "-dc", "--duty-cycle",
        type=float,
        default=None,
        help="Duty cycle: fraction of time image is ON (range 0.01-0.99, default 0.8)"
    )
    
    args = parser.parse_args()

    if args.learn is not None and args.mode == "passive":
        parser.error("--learn cannot be combined with --mode passive")
    try:
        mode = "active" if args.learn is not None else _get_mode(args.mode)
    except ValueError as error:
        parser.error(str(error))

    if mode == "active":
        _run_learning(args, parser)
        return

    if args.difficulty is not None:
        parser.error("--difficulty requires active learning mode")

    if args.random_images and args.image:
        parser.error("--random-images cannot be combined with --image")
    if args.random_interval is not None:
        if not args.random_images:
            parser.error("--random-interval requires --random-images")
        if not args.random_interval > 0:
            parser.error("--random-interval must be greater than 0 seconds")
    if args.random_interval is None:
        args.random_interval = DEFAULT_RANDOM_IMAGE_INTERVAL
    if args.duty_cycle is None:
        args.duty_cycle = 0.8

    if args.hz is None:
        while True:
            try:
                choice = input(f"Enter frequency in Hz (1-240, default {DEFAULT_FREQUENCY}): ").strip()
            except EOFError:
                print("\nError: Frequency input is required.", file=sys.stderr)
                sys.exit(1)
            if not choice:
                args.hz = DEFAULT_FREQUENCY
                break
            try:
                frequency = int(choice)
            except ValueError:
                print("Please enter a whole number between 1 and 240.")
                continue
            if 1 <= frequency <= 240:
                args.hz = frequency
                break
            print("Please enter a frequency between 1 and 240 Hz.")
    
    # Validate frequency
    if args.hz < 1 or args.hz > 240:
        print(f"Error: Frequency must be between 1 and 240 Hz (got {args.hz})")
        sys.exit(1)
    
    # Validate duty cycle
    if args.duty_cycle < 0.01 or args.duty_cycle > 0.99:
        print(f"Error: Duty cycle must be between 0.01 and 0.99 (got {args.duty_cycle})")
        sys.exit(1)

    print(f"\nWARNING: This program flashes images and plays sounds at {args.hz} Hz.")
    print("Do not use it if you or someone nearby is at risk of seizures.")
    try:
        confirmation = input("Press Y and Enter to acknowledge and continue; any other response exits: ")
    except EOFError:
        print("\nError: Warning acknowledgement is required.", file=sys.stderr)
        sys.exit(1)
    if confirmation.strip().lower() != "y":
        print("Exiting without starting FlashClick.")
        return
    
    # Prompt for SVG selection if not specified and multiple SVGs available
    image_path = args.image
    random_folder = None
    if not image_path and not args.random_images:
        images_dir = Path(__file__).parent / "assets" / "images"
        svg_files = sorted(images_dir.rglob("*.svg"))
        
        if len(svg_files) > 1:
            folders = sorted({f.relative_to(images_dir).parts[0] for f in svg_files
                              if len(f.relative_to(images_dir).parts) > 1})
            # Menu options after the images: RANDOM ANY, then one RANDOM <folder> per folder
            random_options = [("RANDOM ANY", None)] + [(f"RANDOM {name}", name) for name in folders]
            last_choice = len(svg_files) + len(random_options)
            print("\nMultiple SVG images available:")
            for i, svg_path in enumerate(svg_files, 1):
                svg_name = svg_path.relative_to(images_dir).as_posix()
                print(f"  {i}. {svg_name}")
            for i, (label, _) in enumerate(random_options, len(svg_files) + 1):
                print(f"  {i}. {label}")
            
            while True:
                try:
                    choice = input(f"\nSelect image (1-{last_choice}): ").strip()
                    choice_idx = int(choice) - 1
                    if 0 <= choice_idx < len(svg_files):
                        image_path = str(svg_files[choice_idx])
                        break
                    elif len(svg_files) <= choice_idx < last_choice:
                        args.random_images = True
                        random_folder = random_options[choice_idx - len(svg_files)][1]
                        break
                    else:
                        print(f"Please enter a number between 1 and {last_choice}")
                except ValueError:
                    print(f"Please enter a valid number between 1 and {last_choice}")
    
    # Prompt for sound selection if not specified and multiple sounds available
    sound_path = args.sound
    if not sound_path:
        sounds_dir = Path(__file__).parent / "assets" / "sounds"
        wav_files = sorted(sounds_dir.glob("*.wav"))
        
        if len(wav_files) > 1:
            print("\nMultiple sound files available:")
            for i, wav_path in enumerate(wav_files, 1):
                wav_name = Path(wav_path).name
                print(f"  {i}. {wav_name}")
            
            while True:
                try:
                    choice = input(f"\nSelect sound (1-{len(wav_files)}): ").strip()
                    choice_idx = int(choice) - 1
                    if 0 <= choice_idx < len(wav_files):
                        sound_path = str(wav_files[choice_idx])
                        break
                    else:
                        print(f"Please enter a number between 1 and {len(wav_files)}")
                except ValueError:
                    print(f"Please enter a valid number between 1 and {len(wav_files)}")
    
    # Prompt for window mode if neither maximize nor fullscreen specified
    fullscreen = args.fullscreen
    maximize = args.maximize
    if not fullscreen and not maximize:
        print("\nWindow display mode:")
        print("  1. Standard (800×600, fixed)")
        print("  2. Maximized (~90% screen, resizable)")
        print("  3. Fullscreen (full screen, no borders)")
        
        while True:
            try:
                choice = input("\nSelect display mode (1-3): ").strip()
                choice_idx = int(choice) - 1
                if choice_idx == 0:
                    # Standard - both False (already set as defaults)
                    break
                elif choice_idx == 1:
                    maximize = True
                    break
                elif choice_idx == 2:
                    fullscreen = True
                    break
                else:
                    print("Please enter a number between 1 and 3")
            except ValueError:
                print("Please enter a valid number between 1 and 3")
    
    if args.duration is None:
        try:
            args.duration = _prompt_passive_duration()
        except ValueError as error:
            parser.error(str(error))

    # Create and run application
    app = FlashClick(
        frequency=args.hz,
        image_path=image_path,
        sound_path=sound_path,
        fullscreen=fullscreen,
        maximize=maximize,
        duration=args.duration,
        duty_cycle=args.duty_cycle,
        random_images=args.random_images,
        random_folder=random_folder,
        random_interval=args.random_interval
    )
    
    try:
        app.run()
    finally:
        app.cleanup()


if __name__ == "__main__":
    main()
