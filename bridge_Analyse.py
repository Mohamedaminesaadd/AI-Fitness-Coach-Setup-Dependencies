import cv2
import time
import numpy as np
import pyttsx3

from pose_engine import PoseEngine
from coach_logic import FuzzyCoach
from exercise_bridge import ExerciseManagerBridge

# ==========================================
# CONFIGURATION VOCALE
# ==========================================
vocal_engine = pyttsx3.init()
vocal_engine.setProperty('rate', 160)


def speak(text):
    vocal_engine.say(text)
    vocal_engine.runAndWait()


# ==========================================
# GLUTE BRIDGE ANALYZER
# ==========================================
def main():
    cap = cv2.VideoCapture(0)

    engine = PoseEngine(complexity=1)
    coach_brain = FuzzyCoach()

    # -------- MANAGER GLUTE BRIDGE --------
    manager = ExerciseManagerBridge(
        threshold_down=15,   # bassin bas
        threshold_up=60,     # bassin haut
        min_hold_time=0.3    # maintien en haut (s)
    )

    baseline_y = None
    last_warn = 0


    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        # -------- PREPROCESS --------
        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (960, 540))
        h, w, _ = frame.shape

        # -------- POSE --------
        frame = engine.find_pose(frame, draw=True)
        lms = engine.get_positions(frame)

        if lms:
            # ===============================
            # 1️⃣ BASSIN – ÉLÉVATION
            # ===============================
            bassin_y = lms[24]["px"][1] ###coordonnée verticale (y) en pixels bassin

            ### baseline_y représente la position du bassin au sol Cela permet de calculer ensuite l’élévation relative du bassin

            if baseline_y is None:
                baseline_y = bassin_y

            elevation_raw = baseline_y - bassin_y


            ### elevation_raw = différence verticale entre le sol et le bassin Cette valeur sert de score brut d’élévation avant filtrage.

            # Recalibration douce quand on revient au sol
            if elevation_raw < 10:
                baseline_y = 0.9 * baseline_y + 0.1 * bassin_y

            # LISSAGE
            ### voir les commentarie dans le page scratch.txt
            alpha = 0.3
            elevation = alpha * elevation_raw + (1 - alpha) * getattr(main, "elev_s", elevation_raw)
            main.elev_s = elevation

            # ===============================
            # 2️⃣ EXTENSION DE HANCHE
            # ===============================
            angle_hanche = engine.calculate_angle(lms, 12, 24, 26)
            hip_error = abs(180 - angle_hanche)
            is_extended = hip_error < 15

            # ===============================
            # 3️⃣ ALIGNEMENT GLOBAL
            # ===============================
            align_error = abs(lms[12]["px"][0] - lms[26]["px"][0])
            is_aligned = align_error < 30

            # ===============================
            # 4️⃣ STABILITÉ DU BASSIN
            # ===============================
            stab = abs(bassin_y - getattr(main, "prev_y", bassin_y))
            main.prev_y = bassin_y

            # ===============================
            # 5️⃣ VALIDATION DU BRIDGE
            # ===============================
            if is_aligned and is_extended:
                rep_done = manager.update_bridge(
                    elevation,
                    hip_error,
                    stab,
                    coach_brain
                )
            else:
                rep_done = False
                manager.feedback = "POSTURE INCORRECTE"

                if time.time() - last_warn > 3:
                    speak("Monte le bassin et gaine")
                    last_warn = time.time()

            if rep_done:
                speak(str(manager.count))
                print(f"Bridge {manager.count} | Qualité {int(manager.last_score)}%")

            # ===============================
            # 6️⃣ COULEUR QUALITÉ
            # ===============================
            if not (is_aligned and is_extended):
                color = (0, 0, 255)
            else:
                color = (0, 255, 0) if manager.last_score > 70 else (0, 255, 255)
                if manager.last_score < 40:
                    color = (0, 0, 255)

            # ===============================
            # 7️⃣ HUD
            # ===============================
            cv2.rectangle(frame, (20, 20), (380, 220), (30, 30, 30), -1)

            cv2.putText(frame, f"BRIDGES : {manager.count}", (40, 65),
                        cv2.FONT_HERSHEY_DUPLEX, 1.1, (255, 255, 255), 2)

            cv2.putText(frame, f"QUALITE : {int(manager.last_score)}%", (40, 110),
                        cv2.FONT_HERSHEY_DUPLEX, 1, color, 2)

            cv2.putText(frame, f"HANCHE : {'OK' if is_extended else 'PLIER'}",
                        (40, 150),
                        cv2.FONT_HERSHEY_DUPLEX, 0.8,
                        (0, 255, 0) if is_extended else (0, 0, 255), 2)

            cv2.putText(frame, f"ALIGNEMENT : {'OK' if is_aligned else 'MAUVAIS'}",
                        (40, 185),
                        cv2.FONT_HERSHEY_DUPLEX, 0.8,
                        (0, 255, 0) if is_aligned else (0, 0, 255), 2)

            # ===============================
            # 8️⃣ BARRE D’ÉLÉVATION
            # ===============================
            cv2.rectangle(frame, (w - 40, 100), (w - 15, 400), (60, 60, 60), -1)
            bar_h = int(np.interp(elevation, [0, 80], [400, 100]))
            cv2.rectangle(frame, (w - 40, bar_h), (w - 15, 400), color, -1)

            # ===============================
            # 9️⃣ SOL VISUEL
            # ===============================
            cv2.line(frame, (0, int(baseline_y)), (200, int(baseline_y)), (255, 0, 0), 2)
            cv2.putText(frame, "SOL", (10, int(baseline_y) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)

        cv2.imshow("AI Coach – Glute Bridge", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
