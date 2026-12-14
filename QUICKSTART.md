# FlashClick - Quick Start Guide

Choose a frequency from 1 to 240 Hz using `--hz`, `-f`, or the startup prompt. Pressing Enter at the prompt selects the 40 Hz default.

## Fastest Way to Get Started

```bash
# From the project directory:
chmod +x flashclick.sh
./flashclick.sh
```

The program will interactively prompt you to:
1. **Choose a frequency** (press Enter for 40 Hz)
2. **Acknowledge the seizure warning** by typing Y and pressing Enter
3. **Choose an image** (if multiple available)
4. **Choose a sound** (if multiple available)
5. **Choose a display mode** (Standard, Maximized, or Fullscreen)

Just type the number and press Enter!

## Common Usage Examples

```bash
# Interactive startup - prompts you for everything
./flashclick.sh

# Skip selection prompts - specify your choices (the warning remains)
./flashclick.sh --hz 40 --image happy_face.svg --sound low_click.wav --maximize

# 60Hz frequency (still shows prompts for image, sound, and display mode)
./flashclick.sh --hz 60

# Maximized window (resizable, scales to ~90% of screen)
./flashclick.sh --maximize

# 100Hz in fullscreen (skips window mode prompt)
./flashclick.sh --hz 100 --fullscreen

# LED matrix with low-pitched sound in maximized window
./flashclick.sh --image leds_red_3x3.svg --sound low_click.wav --maximize

# Happy face with low-pitched click and smooth duty cycle
./flashclick.sh --image happy_face.svg --sound low_click.wav --duty-cycle 0.9

# With custom external image and sound (full paths)
./flashclick.sh --image ~/my_images/my_pic.svg --sound ~/my_sounds/beep.wav --duration 10

# High frequency test (200Hz with LED matrix for 5 seconds in fullscreen)
./flashclick.sh --image leds_red_3x3.svg --hz 200 --duration 5 --fullscreen

# Dramatic 50% flashing effect with low click in maximized window
./flashclick.sh --hz 40 --duty-cycle 0.5 --sound low_click.wav --maximize
```

## Interactive Prompting

When you run `./flashclick.sh` with minimal arguments, you'll see prompts:

```
flashclick.py version 1.0.0
Enter frequency in Hz (1-240, default 40): 60

WARNING: This program flashes images and plays sounds at 60 Hz.
Do not use it if you or someone nearby is at risk of seizures.
Press Y and Enter to acknowledge and continue; any other response exits: Y

Multiple SVG images available:
  1. happy_face.svg
  2. leds_blue_3x3.svg
  3. leds_blue_9x9.svg
  4. leds_green_3x3.svg
  5. leds_green_9x9.svg
  6. leds_red_3x3.svg
  7. leds_red_9x9.svg
  8. leds_yellow_3x3.svg
  9. leds_yellow_9x9.svg

Select image (1-9): 1

Multiple sound files available:
  1. click.wav
  2. low_click.wav

Select sound (1-2): 1

Window display mode:
  1. Standard (800×600, fixed)
  2. Maximized (~90% screen, resizable)
  3. Fullscreen (full screen, no borders)

Select display mode (1-3): 2
```

**To skip selection prompts:** Specify your choices on the command line. The safety warning always requires acknowledgement.

## Command-Line Options

| Option | Short | Long | Example | Description |
|--------|-------|------|---------|-------------|
| Frequency | `-f` | `--hz` | `--hz 60` | Flash frequency in Hz (1-240); prompted if omitted, Enter defaults to 40 |
| Image | `-i` | `--image` | `--image leds_red_3x3.svg` | Filename or path; bare filename uses assets/images/ |
| Sound | `-s` | `--sound` | `--sound low_click.wav` | Filename or path; bare filename uses assets/sounds/ |
| Duty Cycle | `-dc` | `--duty-cycle` | `--duty-cycle 0.8` | On/off ratio (0.01-0.99, default 0.8) |
| Maximize | `-m` | `--maximize` | `--maximize` | Maximize window (~90% of screen, resizable) |
| Fullscreen | `-fs` | `--fullscreen` | `--fullscreen` | Run in fullscreen mode |
| Duration | `-d` | `--duration` | `--duration 30` | Run time in seconds |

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
