import cv2
import time
import numpy as np
import pyttsx3
from pose_engine import PoseEngine
from coach_logic import FuzzyCoach
from exercise_manager import ExerciseManager

# ==========================================
# 1. CONFIGURATION VOCALE
# ==========================================
vocal_engine = pyttsx3.init()
vocal_engine.setProperty('rate', 160)


def speak(text):
    """Annonce vocale du compteur."""
    vocal_engine.say(text)
    vocal_engine.runAndWait()


# ==========================================
# 2. ANALYSEUR DE SQUAT
# ==========================================
def main():
    # Source : 0 pour webcam
    cap = cv2.VideoCapture(0)

    # Initialisation des piliers de l'application
    engine = PoseEngine(complexity=1)
    coach_brain = FuzzyCoach()

    # Configuration SQUAT :
    # Seuil Bas (flexion) : 100° | Seuil Haut (debout) : 155°
    squat_manager = ExerciseManager(threshold_down=100, threshold_up=155)

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        # Préparation visuelle
        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (960, 540))
        h, w, _ = frame.shape

        # Détection via MediaPipe (pose_engine)
        frame = engine.find_pose(frame, draw=True)
        lms = engine.get_positions(frame)

        if lms:
            # --- CALCULS SPÉCIFIQUES AU SQUAT ---

            # 1. Angle principal : Genou (Hanche 24, Genou 26, Cheville 28)
            angle_genou = engine.calculate_angle(lms, 24, 26, 28)

            # 2. Alignement du buste : Épaule-Hanche-Cheville (12, 24, 28)
            # Idéalement proche de 160-170° pour un squat avec buste droit
            angle_corps = engine.calculate_angle(lms, 12, 24, 28)
            align_error = abs(170 - angle_corps)  # Écart par rapport à la posture idéale

            # 3. Stabilité : Mouvement vertical du bassin (Hanche 24)
            y_bassin = lms[24]["px"][1]
            stab_val = abs(y_bassin - getattr(main, "last_y", y_bassin))
            main.last_y = y_bassin

            # --- GESTION DU COMPTEUR ET DU SCORE ---
            # Le manager valide la répétition et calcule le score flou
            rep_done = squat_manager.update(angle_genou, align_error, stab_val, coach_brain)

            if rep_done:
                print(f"Squat {squat_manager.count} - Score Qualité: {int(squat_manager.last_score)}%")
                speak(str(squat_manager.count))  # Dit le numéro de la rep

            # --- INTERFACE UTILISATEUR (HUD) ---
            # Couleur dynamique (Vert = Bon, Jaune = Moyen, Rouge = Mauvais)
            color = (0, 255, 0) if squat_manager.last_score > 70 else (0, 255, 255)
            if squat_manager.last_score < 40: color = (0, 0, 255)

            # Cadre d'informations
            cv2.rectangle(frame, (20, 20), (350, 180), (30, 30, 30), -1)
            cv2.putText(frame, f"SQUATS: {squat_manager.count}", (40, 70),
                        cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 255, 255), 2)
            cv2.putText(frame, f"QUALITE: {int(squat_manager.last_score)}%", (40, 120),
                        cv2.FONT_HERSHEY_DUPLEX, 1, color, 2)
            cv2.putText(frame, f"CONSEIL: {squat_manager.feedback}", (40, 160),
                        cv2.FONT_HERSHEY_DUPLEX, 0.6, (200, 200, 200), 1)

            # Barre d'angle visuelle
            cv2.rectangle(frame, (w - 50, 100), (w - 20, 400), (40, 40, 40), -1)
            # Plus on descend, plus la barre se remplit
            bar_y = int(np.interp(angle_genou, [100, 160], [400, 100]))
            cv2.rectangle(frame, (w - 50, bar_y), (w - 20, 400), color, -1)

        cv2.imshow("IA Fitness Coach - Mode Squat", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()