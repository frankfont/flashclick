# FlashClick - Quick Start Guide

Choose active or passive mode at startup, then choose a frequency from 1 to 240 Hz using `--hz`, `-f`, or the startup prompt. Pressing Enter at the prompt selects the 40 Hz default.

## Fastest Way to Get Started

```bash
# From the project directory:
chmod +x flashclick.sh
./flashclick.sh
```

The program will interactively prompt you to:
1. **Choose active or passive mode**
2. In passive mode, **choose a frequency** (press Enter for 40 Hz)
3. **Acknowledge the seizure warning** by typing Y and pressing Enter
4. **Choose an image** (if multiple available)
5. **Choose a sound** (if multiple available)
6. **Choose a display mode** (Standard, Maximized, or Fullscreen)
7. **Choose a duration** (press Enter for 15 minutes, or choose FOREVER)

Just type the number and press Enter!

## Common Usage Examples

```bash
# Interactive startup - prompts you for everything
./flashclick.sh

# Passive mode; skip selection prompts - specify your choices (the warning remains)
./flashclick.sh --mode passive --hz 40 --image happy_face.svg --sound low_click.wav --maximize --duration 900

# Active mode - select a lesson and answer flashing questions in a 90% screen window
./flashclick.sh --mode active

# 60Hz passive mode (still shows prompts for image, sound, and display mode)
./flashclick.sh --hz 60

# Passive random image mode - new random image every 10 seconds
./flashclick.sh --mode passive --random-images

# Random image mode with a new image every 30 seconds
./flashclick.sh --mode passive --random-images --random-interval 30

# Maximized window (resizable, scales to ~90% of screen)
./flashclick.sh --mode passive --maximize

# 100Hz in fullscreen (skips window mode prompt)
./flashclick.sh --mode passive --hz 100 --fullscreen

# LED matrix with low-pitched sound in maximized window
./flashclick.sh --mode passive --image leds_red_3x3.svg --sound low_click.wav --maximize

# Happy face with low-pitched click and smooth duty cycle
./flashclick.sh --mode passive --image happy_face.svg --sound low_click.wav --duty-cycle 0.9

# With custom external image and sound (full paths)
./flashclick.sh --mode passive --image ~/my_images/my_pic.svg --sound ~/my_sounds/beep.wav --duration 10

# High frequency test (200Hz with LED matrix for 5 seconds in fullscreen)
./flashclick.sh --mode passive --image leds_red_3x3.svg --hz 200 --duration 5 --fullscreen

# Dramatic 50% flashing effect with low click in maximized window
./flashclick.sh --mode passive --hz 40 --duty-cycle 0.5 --sound low_click.wav --maximize

# Active lesson mode - choose a topic and answer flashing questions
./flashclick.sh --mode active
```

## Interactive Prompting

When you run `./flashclick.sh` without a mode, you'll first be prompted for active or passive mode. In passive mode, the remaining prompts look like this:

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

Select image (1-19): 9

Multiple sound files available:
  1. click.wav
  2. low_click.wav

Select sound (1-2): 1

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

**To skip selection prompts:** Specify your choices on the command line. The safety warning always requires acknowledgement.

## Command-Line Options

| Option | Short | Long | Example | Description |
|--------|-------|------|---------|-------------|
| Mode | — | `--mode` | `--mode active` | Active lesson or passive FlashClick; prompted if omitted |
| Learning Lesson | `-l` | `--learn` | `--learn arithmetic/add` | Start active mode and optionally select a lesson |
| Difficulty | — | `--difficulty` | `--difficulty high` | Learning difficulty: low or high; prompted if omitted, Enter defaults to low |
| Frequency | `-f` | `--hz` | `--hz 60` | Flash frequency in Hz (1-240); prompted if omitted, Enter defaults to 40 |
| Image | `-i` | `--image` | `--image leds_red_3x3.svg` | Filename or path; bare filename uses assets/images/ |
| Sound | `-s` | `--sound` | `--sound low_click.wav` | Filename or path; bare filename uses assets/sounds/ |
| Duty Cycle | `-dc` | `--duty-cycle` | `--duty-cycle 0.8` | On/off ratio (0.01-0.99, default 0.8) |
| Maximize | `-m` | `--maximize` | `--maximize` | Maximize window (~90% of screen, resizable) |
| Fullscreen | `-fs` | `--fullscreen` | `--fullscreen` | Run in fullscreen mode |
| Random Images | `-r` | `--random-images` | `--random-images` | Switch to a random image from assets/images/ every 10 seconds (not combinable with `--image`) |
| Random Interval | `-ri` | `--random-interval` | `-r --random-interval 30` | Seconds between random image switches (default 10; requires `--random-images`) |
| Duration | `-d` | `--duration` | `--duration 30` | Run time in seconds; passive mode prompts if omitted (default 15 minutes); 0 means forever |

## Window Display Modes

Three ways to display FlashClick:

```bash
# Standard window (800×600, fastest)
./flashclick.sh

# Maximized window (resizable, ~90% of screen)
./flashclick.sh --maximize
./flashclick.sh -m

# Fullscreen (full screen, press ESC to exit)
./flashclick.sh --fullscreen
./flashclick.sh -fs
```

**Key Difference**: 
- **Standard** = Quick, predictable 800×600 window
- **Maximized** = Larger display, resizable, image auto-scales
- **Fullscreen** = Maximum visibility, no window borders

## Smart Asset Path Resolution

**Both `--image` and `--sound` use smart path handling:**

```bash
# Just filename - looks in assets/images/ or assets/sounds/ automatically
./flashclick.sh --image happy_face.svg
./flashclick.sh --image leds_red_3x3.svg
./flashclick.sh --sound click.wav
./flashclick.sh --sound low_click.wav

# Full path - uses exactly as specified
./flashclick.sh --image assets/images/happy_face.svg
./flashclick.sh --sound assets/sounds/low_click.wav
./flashclick.sh --image ~/my_images/custom.png
./flashclick.sh --sound ~/my_sounds/beep.wav
```

No need to type the full path for built-in assets - just the filename!

## Available Built-in Assets

### Images
- `happy_face.svg` - Friendly yellow happy face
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

### Sounds
- `click.wav` - High-pitched click (~1kHz)
- `low_click.wav` - Low-pitched click (~200Hz)

**Auto-Selection**: If you don't specify an image or sound and multiple options exist, the program will prompt you to choose!

## What the Script Does

When you run `./flashclick.sh`:

1. ✓ Checks if virtual environment exists, creates if needed
2. ✓ Installs Python dependencies (pygame, numpy)
3. ✓ Generates default assets (happy face SVG, both click sounds)
4. ✓ Runs the program with your arguments
5. ✓ Optionally prompts you to select image/sound if multiple available

**Everything is automatic!** You don't need to manage the virtual environment manually.

## Controls

| Key | Action |
|-----|--------|
| **ESC** | Exit program |
| **Close Window** | Exit program |

## Troubleshooting

### "Permission denied: ./flashclick.sh"
Make the script executable:
```bash
chmod +x flashclick.sh
```

### "pygame not found"
The virtual environment will install dependencies automatically. If you see this:
```bash
rm -rf venv
./flashclick.sh
```

### No sound or image appears
Ensure assets exist:
```bash
python3 generate_assets.py
```

### Want to use a different image or sound?
```bash
./flashclick.sh --image /path/to/your/image.svg --sound /path/to/your/sound.wav
```

Supported image formats: SVG, PNG, JPG, GIF, BMP
Supported sound formats: WAV, OGG, FLAC, etc. (Pygame mixer)

## Manual Setup (If Preferred)

If you prefer to set up manually without the shell script:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python generate_assets.py
python flashclick.py --hz 40
```

But honestly, `./flashclick.sh` is easier! 😊
