# FlashClick - Configurable Flash and Sound Program

![FlashClick logo](assets/flashclick_logo.svg)

A simple Python 3 program that flashes an image and plays a clicking sound at a selected frequency from 1 to 240 Hz. The default is 40 Hz.

> **Warning:** This program uses repeated sounds and flashing lights that may trigger seizures. Read [WARNING.md](WARNING.md) before using it.

Before starting the display or sound, the program shows a warning with the selected frequency. Type **Y** and press Enter to acknowledge it and continue; any other response exits.

## Documentation

- [Quick-start guide](QUICKSTART.md) for common commands and options
- [Possible benefits](POSSIBLE_BENEFITS.md) for background on 40 Hz exposure
- [Safety warning](WARNING.md) for seizure-related cautions

## Features

- **Configurable frequency**: Choose 1–240 Hz; 40 Hz is the default
- **Adjustable duty cycle**: Clean flashing (default 80% on, 20% off for smooth visuals)
- **Pre-rendered graphics**: Image cached at startup, no resampling artifacts
- **Custom images**: Use any SVG, PNG, JPG, or other image format
- **Custom sounds**: Choose from multiple audio files or provide your own
- **Built-in assets**: Happy face and colored 3×3 and 9×9 LED matrix SVGs, inspirational text SVGs, with high and low click sounds
- **Interactive prompting**: Prompts for active/passive mode, frequency, images, sounds, and display mode
- **Flexible window modes**: Standard, maximized, or fullscreen display
- **Resizable window**: Adjust window size dynamically, image auto-scales
- **Random image mode**: With `--random-images`, switches to a randomly chosen image from `assets/images/` every 10 seconds (change with `--random-interval`)
- **Duration control**: Choose a passive session duration or run indefinitely
- **Cross-platform**: Works on Windows, macOS, and Linux

## Installation & Quick Start

### Using the Shell Script (Easiest - Recommended) ⭐

The `flashclick.sh` script automatically creates and manages the virtual environment:

```bash
# Make it executable (first time only)
chmod +x flashclick.sh

# Interactive startup - prompts you to choose active/passive mode and settings
./flashclick.sh

# Select 60 Hz (asks for mode and remaining settings)
./flashclick.sh --hz 60

# Passive mode; skip selection prompts by specifying options (the warning remains)
./flashclick.sh --mode passive --hz 40 --image happy_face.svg --sound low_click.wav --maximize --duration 900

# Active learning mode; choose a lesson and flash the questions in a 90% window
./flashclick.sh --mode active

# Passive fullscreen with custom image and sound (warning only)
./flashclick.sh --mode passive --hz 40 --image leds_red_3x3.svg --sound low_click.wav --fullscreen --duration 900

# 10-second test run
./flashclick.sh --duration 10
```

The script will:
- Create a virtual environment (if not already present)
- Install dependencies automatically
- Generate assets (if needed)
- Run the program with your arguments

### Using a Virtual Environment (Manual Setup)

Alternatively, set up manually:

```bash
python3 -m venv venv
source venv/bin/activate
python3 -m pip install -r requirements.txt
python flashclick.py --hz 40
```

### Quick Install (System-wide)

Or install globally (not recommended):

```bash
pip install -r requirements.txt
python flashclick.py
```

## Command-line Options

```
-f, --hz HZ              Frequency in Hz (1-240; prompted if omitted, default: 40)
-i, --image PATH        Path/filename of SVG or image file
                         • Just filename: assumes assets/images/FILENAME
                         • Full path: uses as-is (backward compatible)
                         • Auto-prompts if multiple available and not specified
-r, --random-images     Switch to a random image from assets/images/ every 10 seconds
                         • Never repeats the same image twice in a row
                         • Skips the image prompt; cannot be combined with --image
-ri, --random-interval SECONDS
                         Seconds between random image switches (default: 10;
                         requires --random-images; must be greater than 0)
-s, --sound PATH        Path/filename of WAV audio file
                         • Just filename: assumes assets/sounds/FILENAME
                         • Full path: uses as-is (backward compatible)
                         • Auto-prompts if multiple available and not specified
-dc, --duty-cycle DC    Duty cycle fraction (0.01-0.99, default: 0.8 = 80% on)
-fs, --fullscreen       Run in fullscreen mode
-m, --maximize          Maximize window (ignored if fullscreen is enabled)
-d, --duration SECONDS  Run for specified seconds (passive mode prompts if omitted;
                         0 means forever)
--mode MODE             active learning or passive FlashClick (prompted if omitted)
-l, --learn [LESSON]    Start active mode, optionally select a lesson
--difficulty LEVEL      Learning difficulty: low or high (prompted if omitted)
```

## Learning Modules

If you omit `--mode`, FlashClick asks whether to run **active** or **passive** mode. Passive mode keeps the existing image-selection, flashing, and sound experience. Active mode lets you choose a lesson and answer generated questions; the question, choices, and feedback flash with the click sound. Active mode opens in a window using about 90% of the screen by default.

```bash
./flashclick.sh --mode active
./flashclick.sh --mode passive
./flashclick.sh --learn arithmetic/add
./flashclick.sh --learn assets/learning/arithmetic/divide.json --fullscreen
```

`--learn` is a shortcut for active mode. Omit its lesson name to choose from the JSON lessons in `assets/learning/`. A lesson's `setup.module` value selects a Python class from `modules/learning/`; the JSON filename stem is passed to the module as its topic. For example, `"module": "Math"` loads `modules/learning/math.py` and passes topics such as `add`, `subtract`, `multiply`, `divide`, or `percent`. `number_of_questions` can be a positive number or `"ASK"`; pressing Enter at the prompt selects 5. `style` can be `"multiple_choice"`, `"typed_answer"`, or `"ASK"` to choose at startup. The usual seizure warning and `--hz`, `--duty-cycle`, `--sound`, and `--duration` options apply; image-specific options cannot be combined with active mode.

The setup also asks whether to show timed results (press Enter for yes). On completing a timed quiz, the results show total elapsed time through the final answer and average answer times for correct and incorrect questions. The total includes time spent on feedback between questions; the averages do not. An average is shown as `N/A` when there are no answers in that category. Set `timed_results` to `true`, `false`, or `"ASK"` in a lesson's module setup; omitted settings default to `"ASK"`.

Quiz difficulty is prompted during setup; press Enter for low, or pass `--difficulty low` or `--difficulty high`. A lesson can also set `difficulty` to `"low"`, `"high"`, or `"ASK"`; the command-line option takes precedence. Currently, difficulty affects only `CustomQuestions` multiple-choice answers.

The `CustomQuestions` module uses lesson data such as `assets/learning/geography/europe_capitals.json`. `"Question format"` contains placeholders for question fields; `"answer"` can provide a template such as `"{capital}"`. If `"answer"` is omitted, each record must have exactly one field outside the question format, used as the answer. An optional `"trick_answers"` setting such as `"{otherCities}"` names a record field containing a list of alternative answers. Template values and answers must be nonempty strings.

At high difficulty, choices preferentially use a question's trick answers and fill remaining slots with other questions' answers. If no trick answers are available, the quiz reports this and uses other answers. Low difficulty excludes trick answers. Duplicate choices and the correct answer are removed from the trick list. Questions are shuffled and all records are used before repeating. Multiple-choice questions require at least two distinct choices; typed answers are case-insensitive.

To add a module, create a Python file using the class name in snake case and subclass `LearningModule`. For this example, save the class in `modules/learning/history.py` and use `"module": "History"` in its lesson JSON:

```python
from modules.learning.base import LearningModule, LearningQuestion


class History(LearningModule):
    def next_question(self):
        return LearningQuestion(
            prompt="What year did the United States declare independence?",
            answer="1776",
            choices=("1776", "1789", "1812", "1865"),
        )
```

The module receives `topic` and `settings` in its constructor and implements `next_question()`, returning a `LearningQuestion` with a prompt, answer, optional explanation, and (for multiple choice) two to four choices. Plugin Python code runs in the FlashClick process, so only use modules you trust. Learning mode also supports `--fullscreen` and `--maximize`.

## Window Modes

FlashClick supports three window display modes:

### Standard Window (Default)
- Fixed size: 800×600 pixels
- Use when you want a predictable window size
- Quickest to launch

```bash
./flashclick.sh                           # Standard 800×600 window
```

### Maximized Window
- Uses ~90% of your monitor resolution
- Window is resizable - drag edges to adjust size
- Image automatically scales to fit window
- Great for larger displays or high-visibility scenarios

```bash
./flashclick.sh --maximize                # Maximized window
./flashclick.sh -m --hz 60                # Short form
```

### Fullscreen Mode
- Takes entire screen, no window borders
- Maximum immersion and visibility
- Press ESC to exit
- Ideal for presentations or dedicated stimulus display

```bash
./flashclick.sh --fullscreen              # Full screen mode
./flashclick.sh -fs --hz 100              # High frequency fullscreen
```

**Note**: The `--maximize` flag is ignored when `--fullscreen` is enabled.

## Interactive Prompting at Startup

When you run `./flashclick.sh` without specifying a mode, FlashClick first asks whether to start active learning or passive FlashClick. In passive mode, it then prompts for settings such as frequency, image, sound, and display mode:

```
flashclick.py version 1.1.0
Select mode:
  1. Active learning session
  2. Passive FlashClick (images and sound)
Choose active or passive (1-2): 2

Enter frequency in Hz (1-240, default 40): 60

WARNING: This program flashes images and plays sounds at 60 Hz.
Do not use it if you or someone nearby is at risk of seizures.
Press Y and Enter to acknowledge and continue; any other response exits: Y

Multiple SVG images available:
  1. leds/leds_blue_3x3.svg
  2. leds/leds_blue_9x9.svg
  3. leds/leds_green_3x3.svg
  4. leds/leds_green_9x9.svg
  5. leds/leds_red_3x3.svg
  6. leds/leds_red_9x9.svg
  7. leds/leds_yellow_3x3.svg
  8. leds/leds_yellow_9x9.svg
  9. misc/happy_face.svg
  10. misc/trees_pine.svg
  11. words/words_ewrip.svg
  12. words/words_tdoyt.svg
  13. words/words_twac.svg
  14. words/words_wswwapts.svg
  15. words/words_yatpbsar.svg
  16. RANDOM ANY
  17. RANDOM leds
  18. RANDOM misc
  19. RANDOM words

Select image (1-19): 5

Multiple sound files available:
  1. click.wav
  2. low_click.wav

Select sound (1-2): 2

Window display mode:
  1. Standard (800×600, fixed)
  2. Maximized (~90% screen, resizable)
  3. Fullscreen (full screen, no borders)

Select display mode (1-3): 2

Session duration:
  1. 5 minutes
  2. 10 minutes
  3. 15 minutes (default)
  4. 30 minutes
  5. 60 minutes
  6. FOREVER
Select duration (1-6, default 3):
```

**How it works:**
- If you omit `--mode`, choose active learning or passive FlashClick first
- In active mode, choose a lesson, question count, and question style; prompts and answers flash with the click sound in a 90%-screen window
- If you omit `--hz` or `-f`, enter a frequency or press Enter for 40 Hz
- If you have multiple images, you'll be prompted to pick one, or choose a **RANDOM** option (listed last) to switch to a random image every 10 seconds: **RANDOM ANY** picks from images in any folder (same as `--random-images`), and **RANDOM &lt;folder&gt;** (e.g. `RANDOM leds`) picks only from that folder
- If you have multiple sounds, you'll be prompted to pick one
- In passive mode, you'll be prompted for display mode (unless you use `-m` or `-fs` flags); active mode uses a 90%-screen window by default
- In passive mode, choose a duration or press Enter for 15 minutes; FOREVER runs until ESC or the window is closed. `--duration` skips this prompt and accepts seconds; `--duration 0` runs forever.
- Just type the number and press Enter!

**To skip selection prompts:**
Specify your choices via command-line parameters:
```bash
./flashclick.sh --mode passive --hz 40 --image leds_red_3x3.svg --sound low_click.wav --maximize --duration 900
```

## Image and Sound Path Resolution

Both `--image` and `--sound` use smart path resolution:

```bash
# Just filename - automatically looks in assets/images/ or assets/sounds/
./flashclick.sh --image happy_face.svg --sound low_click.wav

# Full path - uses exactly as specified (backward compatible)
./flashclick.sh --image assets/images/happy_face.svg --sound assets/sounds/click.wav

# Custom external paths
./flashclick.sh --image ~/my_images/my_pic.svg --sound ~/my_sounds/beep.wav
```

## Available Built-in Assets

### Images (in `assets/images/`)
Images can be grouped into subfolders (e.g. `leds/`, `misc/`, `words/`); the selection menu shows them as `folder/filename`, and `--image` accepts either a bare filename or `folder/filename`. Random mode also includes images in subfolders.

- `happy_face.svg` - Friendly yellow happy face (default)
- `trees_pine.svg` - Collection of bright green simple pine trees
- `leds_red_3x3.svg` - 3×3 matrix of bright red circles
- `leds_yellow_3x3.svg` - 3×3 matrix of bright yellow circles
- `leds_green_3x3.svg` - 3×3 matrix of bright green circles
- `leds_blue_3x3.svg` - 3×3 matrix of bright blue circles
- `leds_red_9x9.svg` - 9×9 matrix of bright red circles
- `leds_yellow_9x9.svg` - 9×9 matrix of bright yellow circles
- `leds_green_9x9.svg` - 9×9 matrix of bright green circles
- `leds_blue_9x9.svg` - 9×9 matrix of bright blue circles
- `words_ewrip.svg` - "Everything within reach is possible"
- `words_tdoyt.svg` - "Tomorrow depends on you today"
- `words_twac.svg` - "Thoughts Words Actions Character"
- `words_wswwapts.svg` - "We see what we are prepared to see"
- `words_yatpbsar.svg` - "You are the person between stimulus and response"

### Sounds (in `assets/sounds/`)
- `click.wav` - High-pitched click (~1kHz, default)
- `low_click.wav` - Low-pitched click (~200Hz)

**Auto-Selection**: If multiple images/sounds are available and you don't specify one, the program will prompt you to choose.

## Understanding Duty Cycle

Duty cycle controls the on/off ratio. For example, at a requested frequency of 40 Hz:
- **0.5 (50%)**: Image on 12.5ms, off 12.5ms at 40Hz (very flickery)
- **0.8 (80%)**: Image on 20ms, off 5ms at 40Hz (default - clean and smooth) ⭐
- **0.9 (90%)**: Image on 22.5ms, off 2.5ms at 40Hz (even smoother, brief flashes)

The default 80% duty cycle provides clean visuals with minimal rasterization artifacts.

Examples:
```bash
./flashclick.sh --duty-cycle 0.8    # 80% on (default, cleanest)
./flashclick.sh --duty-cycle 0.5    # 50% on (dramatic flashing)
./flashclick.sh --duty-cycle 0.9    # 90% on (very smooth)
```

## Keyboard Controls

- **ESC** or **Close Window**: Exit the program

## Project Structure

```
flashclick/
├── flashclick.py                 # Main program
├── flashclick.sh                 # Launcher and virtual environment setup
├── generate_assets.py            # Generates the happy face and click sounds
├── requirements.txt              # Python dependencies
├── README.md                     # This guide
├── QUICKSTART.md                 # Quick-start guide
├── WARNING.md                    # Safety warning
├── POSSIBLE_BENEFITS.md          # Background on 40 Hz research
├── LICENSE                       # License
├── .gitignore                    # Git exclusions
├── tests/
│   ├── test_startup_warning.py   # Startup, version, and warning tests
│   └── test_random_images.py     # Random image mode tests
└── assets/
    ├── flashclick_logo.svg       # Project logo (not part of the image menu)
    ├── images/
    │   ├── leds/
    │   │   ├── leds_{blue,green,red,yellow}_3x3.svg
    │   │   └── leds_{blue,green,red,yellow}_9x9.svg
    │   ├── misc/
    │   │   ├── happy_face.svg
    │   │   └── trees_pine.svg
    │   └── words/
    │       ├── words_ewrip.svg
    │       ├── words_tdoyt.svg
    │       ├── words_twac.svg
    │       ├── words_wswwapts.svg
    │       └── words_yatpbsar.svg
    └── sounds/
        ├── click.wav
        └── low_click.wav
```

## How It Works

1. **Display**: Image displays for the "on" portion of the duty cycle, black screen for "off"
2. **Audio**: Click sound plays at the start of each flash cycle
3. **Rendering**: Image is pre-scaled and cached at startup, ensuring zero resampling artifacts
4. **Timing**: Pygame's clock controls the requested frequency; actual timing depends on the system and display
5. **Asset Organization**: Images in `assets/images/`, sounds in `assets/sounds/`
6. **Path Resolution**: Bare filenames auto-resolve to `assets/SUBDIR/filename`
7. **Sound Selection**: Prompts for sound if multiple available, just like images
8. **Duty Cycle**: 80% default (20ms on, 5ms off at 40Hz) for clean, smooth visuals

**Example - 40Hz with 80% duty cycle:**
- Each cycle = 25ms (1/40th of a second)
- Image on = 20ms (80%)
- Image off = 5ms (20%)
- Much cleaner visuals than the previous 50% duty cycle

## Regenerating Assets

```bash
python generate_assets.py
```

## Requirements

- Python 3.6+
- pygame 2.1.0+
- numpy 1.20.0+
