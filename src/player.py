import os
import time

import pygame


def play(midi_path: str) -> None:
    try:
        pygame.init()
        pygame.mixer.init()
        pygame.mixer.music.load(midi_path)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
    finally:
        pygame.mixer.quit()
        pygame.quit()
        if os.path.exists(midi_path):
            os.remove(midi_path)
