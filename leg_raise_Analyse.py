import cv2
import time
import numpy as np
import pyttsx3
from pose_engine import PoseEngine
from coach_logic import FuzzyCoach
from exercise_manager import ExerciseManager

# ==========================================
# 1. CONFIGURATION VOCALE LOCALE
# ==========================================
vocal_engine = pyttsx3.init()
vocal_engine.setProperty('rate', 160)


def speak(text):
    """Annonce vocale pour le suivi des répétitions."""
    vocal_engine.say(text)
    vocal_engine.runAndWait()


# ==========================================
# 2. ANALYSEUR DE LEG RAISE
# ==========================================
def main():
    # Source : 0 pour webcam ou chemin vers une vidéo
    video_path = 0
    cap = cv2.VideoCapture(video_path)

    engine = PoseEngine(complexity=1)
    coach_brain = FuzzyCoach()

    # Configuration LEG RAISE :
    # Les jambes sont levées (angle fermé) < 90°
    # Les jambes sont au sol (angle ouvert) > 140°
    leg_manager = ExerciseManager(threshold_down=90, threshold_up=140)

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (960, 540))
        h, w, _ = frame.shape

        # Détection de pose
        frame = engine.find_pose(frame, draw=True)
        lms = engine.get_positions(frame)

        if lms:
            # --- MÉTRIQUES SPÉCIFIQUES ---

            # 1. Angle de flexion de la hanche (Épaule 12, Hanche 24, Genou 26)
            angle_hanche = engine.calculate_angle(lms, 12, 24, 26)

            # 2. Alignement du buste (Stabilité du dos au sol)
            # On mesure l'écart vertical entre épaule et hanche
            epaule_y = (lms[11]["px"][1] + lms[12]["px"][1]) / 2
            hanche_y = (lms[23]["px"][1] + lms[24]["px"][1]) / 2
            align_val = abs(epaule_y - hanche_y)

            # 3. Stabilité du mouvement (Oscillation de la hanche)
            y_hanche = lms[24]["px"][1]
            stab_val = abs(y_hanche - getattr(main, "prev_y", y_hanche)) / 5
            main.prev_y = y_hanche

            # --- MISE À JOUR LOGIQUE ---
            # Pour cet exercice, la "descente" est quand l'angle diminue (jambes montent)
            rep_done = leg_manager.update(angle_hanche, align_val, stab_val, coach_brain)

            if rep_done:
                print(f"Rep: {leg_manager.count} | Score: {int(leg_manager.last_score)}%")
                speak(str(leg_manager.count))

            # --- INTERFACE (HUD) ---
            color = (0, 255, 0) if leg_manager.last_score > 70 else (0, 255, 255)
            if leg_manager.last_score < 40: color = (0, 0, 255)

            cv2.rectangle(frame, (20, 20), (380, 180), (30, 30, 30), -1)
            cv2.putText(frame, f"LEG RAISE: {leg_manager.count}", (40, 70),
                        cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 255, 255), 2)
            cv2.putText(frame, f"QUALITE: {int(leg_manager.last_score)}%", (40, 120),
                        cv2.FONT_HERSHEY_DUPLEX, 1, color, 2)
            cv2.putText(frame, f"INFO: {leg_manager.feedback}", (40, 160),
                        cv2.FONT_HERSHEY_DUPLEX, 0.7, (200, 200, 200), 1)

            # Barre de progression latérale
            cv2.rectangle(frame, (w - 50, 100), (w - 20, 400), (50, 50, 50), -1)
            bar_h = int(np.interp(angle_hanche, [90, 150], [100, 400]))
            cv2.rectangle(frame, (w - 50, bar_h), (w - 20, 400), color, -1)

        cv2.imshow("IA Coach - Lying Leg Raise", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()