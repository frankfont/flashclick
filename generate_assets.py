#!/usr/bin/env python3
"""
Generate default assets for flashclick.py:
- happy_face.svg: A simple happy face SVG
- click.wav: A high-pitched click sound (200ms, 1kHz sine wave)
- low_click.wav: A low-pitched click sound (200ms, 200Hz sine wave)
"""

import os
import struct
import wave
from pathlib import Path


def generate_happy_face_svg():
    """Create a simple happy face SVG at high resolution."""
    svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg width="800" height="800" viewBox="0 0 800 800" xmlns="http://www.w3.org/2000/svg">
  <!-- Yellow face background -->
  <circle cx="400" cy="400" r="360" fill="#FFD700" stroke="#FFA500" stroke-width="12"/>
  
  <!-- Left eye -->
  <circle cx="300" cy="320" r="40" fill="#000000"/>
  
  <!-- Right eye -->
  <circle cx="500" cy="320" r="40" fill="#000000"/>
  
  <!-- Happy mouth (smile) -->
  <path d="M 280 480 Q 400 580 520 480" stroke="#000000" stroke-width="16" fill="none" stroke-linecap="round"/>
  
  <!-- Blush (left) -->
  <circle cx="200" cy="440" r="32" fill="#FFB6C1" opacity="0.6"/>
  
  <!-- Blush (right) -->
  <circle cx="600" cy="440" r="32" fill="#FFB6C1" opacity="0.6"/>
</svg>
'''
    return svg_content


def generate_click_wav(output_path, duration=0.2, frequency=1000, sample_rate=44100):
    """
    Generate a simple click sound (sine wave tone).
    
    Args:
        output_path: Path to save the WAV file
        duration: Duration in seconds
        frequency: Tone frequency in Hz
        sample_rate: Sample rate in Hz
    """
    import math
    
    # Calculate number of samples
    num_samples = int(sample_rate * duration)
    
    # Generate sine wave
    samples = []
    amplitude = 32767  # Max value for 16-bit audio
    
    for i in range(num_samples):
        # Simple sine wave
        sample = amplitude * math.sin(2.0 * math.pi * frequency * i / sample_rate)
        # Apply envelope (fade in and out) for smooth click
        envelope = 1.0
        fade_samples = int(sample_rate * 0.01)  # 10ms fade
        
        if i < fade_samples:
            envelope = i / fade_samples
        elif i > num_samples - fade_samples:
            envelope = (num_samples - i) / fade_samples
        
        sample = int(sample * envelope)
        samples.append(sample)
    
    # Write WAV file
    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        
        for sample in samples:
            wav_file.writeframes(struct.pack('<h', sample))


def main():
    """Generate all assets."""
    assets_dir = Path(__file__).parent / "assets"
    assets_dir.mkdir(exist_ok=True)
    
    # Create subdirectories
    images_dir = assets_dir / "images"
    sounds_dir = assets_dir / "sounds"
    images_dir.mkdir(exist_ok=True)
    sounds_dir.mkdir(exist_ok=True)
    
    # Generate SVG
    svg_path = images_dir / "misc" / "happy_face.svg"
    svg_path.parent.mkdir(exist_ok=True)
    svg_content = generate_happy_face_svg()
    with open(svg_path, 'w') as f:
        f.write(svg_content)
    print(f"✓ Generated {svg_path}")
    
    # Generate high-pitched click (1kHz)
    click_path = sounds_dir / "click.wav"
    generate_click_wav(str(click_path), duration=0.15, frequency=1000)
    print(f"✓ Generated {click_path} (1kHz - high pitch)")
    
    # Generate low-pitched click (200Hz)
    low_click_path = sounds_dir / "low_click.wav"
    generate_click_wav(str(low_click_path), duration=0.15, frequency=200)
    print(f"✓ Generated {low_click_path} (200Hz - low pitch)")
    
    print("\nAssets generated successfully!")


if __name__ == "__main__":
    main()
