import numpy as np
import time


class ExerciseManager:
    def __init__(self, threshold_down, threshold_up, min_bottom_time=0.4):
        self.threshold_down = threshold_down
        self.threshold_up = threshold_up
        self.min_bottom_time = min_bottom_time

        self.count = 0
        self.state = 0
        self.last_score = 0
        self.feedback = "Prêt !"

        self.bottom_start_time = None

        self.rep_angles = []
        self.rep_aligns = []
        self.rep_stabs = []

    def update(self, angle, align_error, stability, fuzzy_brain):###Appelée à chaque frame vidéo. On accumule les données tant que la répétition n’est pas terminée.

        self.rep_angles.append(angle)
        self.rep_aligns.append(align_error) ###erreur d’alignement postural
        self.rep_stabs.append(stability)

        ###Ces valeurs sont accumulées pendant toute la répétition pour une analyse globale à la fin.

        rep_finished = False

        ### etat 0 haut

        if self.state == 0 and angle <= self.threshold_down:
            self.state = 1
            self.bottom_start_time = time.time()
            self.feedback = "Maintiens..."

        elif self.state == 1 and angle >= self.threshold_up:
            time_in_bottom = time.time() - self.bottom_start_time

            if time_in_bottom >= self.min_bottom_time:
                self.count += 1
                self.feedback = "Bien !"
                rep_finished = True
            else:
                self.feedback = "Plus lent !"

            self.state = 0

        if rep_finished:
            best_angle = min(self.rep_angles)

            amp_score = np.interp(
                best_angle,
                [self.threshold_down, self.threshold_down + 35],
                [100, 0]
            )

            avg_align = np.mean(self.rep_aligns)
            avg_stab = np.mean(self.rep_stabs)

            self.last_score = fuzzy_brain.evaluate(
                amp_score,
                avg_align,
                avg_stab
            )

            self.rep_angles.clear()
            self.rep_aligns.clear()
            self.rep_stabs.clear()

            return True

        return False


### Détecter une répétition complète
### Vérifier qu’elle est bien exécutée
### Évaluer sa qualité
### Retourner True uniquement si la répétition est valide