import numpy as np
import time


class ExerciseManagerBridge:
    def __init__(self, threshold_down, threshold_up, min_hold_time=0.3):
        self.threshold_down = threshold_down
        self.threshold_up = threshold_up
        self.min_hold_time = min_hold_time

        self.count = 0
        self.state = 0
        self.last_score = 0
        self.feedback = "Prêt !"

        self.hold_start_time = None

        self.rep_elev = []
        self.rep_align = []
        self.rep_stab = []

    def update_bridge(self, elevation, align_error, stability, fuzzy_brain):

        self.rep_elev.append(elevation) ###On garde toutes les valeurs de la répétition en cours
        self.rep_align.append(align_error)
        self.rep_stab.append(stability)

        rep_finished = False

        # ⬆️ montée
        if self.state == 0 and elevation >= self.threshold_up:
            self.state = 1
            self.hold_start_time = time.time()
            self.feedback = "Maintiens !"

        # ⬇️ descente
        elif self.state == 1 and elevation <= self.threshold_down:
            hold_time = time.time() - self.hold_start_time

            if hold_time >= self.min_hold_time:
                self.count += 1
                rep_finished = True
                self.feedback = "Excellent !"
            else:
                self.feedback = "Maintiens plus longtemps"

            self.state = 0

        # 🎯 scoring
        if rep_finished:
            amp = max(self.rep_elev)

            amp_score = np.interp(
                amp,
                [self.threshold_down, self.threshold_up],
                [0, 100]
            )

            avg_align = np.mean(self.rep_align)
            avg_stab = np.mean(self.rep_stab)

            self.last_score = fuzzy_brain.evaluate(
                amp_score,
                avg_align,
                avg_stab
            )

            self.rep_elev.clear()
            self.rep_align.clear()
            self.rep_stab.clear()

            return True

        return False
