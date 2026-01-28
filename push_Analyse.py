import coach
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
    vocal_engine.say(text)
    vocal_engine.runAndWait()


# ==========================================
# 2. PROGRAMME PRINCIPAL
# ==========================================
def main():
    video_path = 0  # webcam
    cap = cv2.VideoCapture(video_path)

    engine = PoseEngine(complexity=1)
    coach_brain = FuzzyCoach()

    # PUSH-UP CONFIG
    pushup_manager = ExerciseManager(
        threshold_down=70,
        threshold_up=160
    )

    # Contrôle horizontalité
    HORIZONTAL_TOLERANCE = 10  # degrés


    last_warn_time = 0

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (960, 540))
        frame = cv2.resize(frame, (960, 540))
        h, w, _ = frame.shape

        frame = engine.find_pose(frame, draw=True)
        lms = engine.get_positions(frame)

        if lms:
            # ===============================
            # 1️⃣ ANGLE COUDE (push-up)
            # ===============================
            angle_coude = engine.calculate_angle(lms, 12, 14, 16)

            # ===============================
            # 2️⃣ HORIZONTALITÉ DU CORPS
            # ===============================
            angle_corps = engine.calculate_angle(lms, 12, 24, 28)
            align_error = abs(180 - angle_corps)
            is_horizontal = align_error < HORIZONTAL_TOLERANCE

            # ===============================
            # 3️⃣ STABILITÉ
            # ===============================
            y_epaule = lms[12]["px"][1]
            stab_val = abs(y_epaule - getattr(main, "last_y", y_epaule)) ###On mesure la différence verticale de l’épaule entre deux frames successives
            main.last_y = y_epaule

            # ===============================
            # 4️⃣ VALIDATION PUSH-UP
            # ===============================
            if is_horizontal:
                rep_done = pushup_manager.update(
                    angle_coude,
                    align_error,
                    stab_val,
                    coach_brain
                )
            else:
                rep_done = False
                pushup_manager.feedback = "CORPS NON HORIZONTAL"

                # Feedback vocal (pas trop fréquent)
                if time.time() - last_warn_time > 3:
                    speak("Gaine ton corps")
                    last_warn_time = time.time()

            if rep_done:
                speak(str(pushup_manager.count))

            # ===============================
            # 5️⃣ COULEURS DYNAMIQUES
            # ===============================
            if not is_horizontal:
                color = (0, 0, 255)
            else:
                color = (0, 255, 0) if pushup_manager.last_score > 70 else (0, 255, 255)
                if pushup_manager.last_score < 40:
                    color = (0, 0, 255)

            # ===============================
            # 6️⃣ HUD
            # ===============================
            cv2.rectangle(frame, (0, 0), (420, 210), (25, 25, 25), -1)

            cv2.putText(frame, f"POMPES : {pushup_manager.count}", (20, 50),
                        cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 255, 255), 2)

            cv2.putText(frame, f"QUALITE : {int(pushup_manager.last_score)}%", (20, 95),
                        cv2.FONT_HERSHEY_DUPLEX, 1, color, 2)

            cv2.putText(frame, f"POSTURE : {'OK' if is_horizontal else 'MAUVAISE'}",
                        (20, 140),
                        cv2.FONT_HERSHEY_DUPLEX, 0.9,
                        (0, 255, 0) if is_horizontal else (0, 0, 255),
                        2)

            cv2.putText(frame, f"ETAT : {pushup_manager.feedback}", (20, 180),
                        cv2.FONT_HERSHEY_DUPLEX, 0.7, (200, 200, 200), 1)

            # ===============================
            # 7️⃣ BARRE D’AMPLITUDE
            # ===============================
            cv2.rectangle(frame, (w - 40, 100), (w - 15, 400), (60, 60, 60), -1)
            bar_h = int(np.interp(angle_coude, [70, 160], [400, 100]))
            cv2.rectangle(frame, (w - 40, bar_h), (w - 15, 400), color, -1)

        cv2.imshow("AI Push-Up Coach", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
