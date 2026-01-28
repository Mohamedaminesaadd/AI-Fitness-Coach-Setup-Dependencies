import cv2
import mediapipe as mp
import math
import numpy as np


class PoseEngine:
    def __init__(self, detection_con=0.5, track_con=0.5, complexity=1):
        """
        Initialise le moteur de détection de pose.
        :param complexity: 0 (Rapide), 1 (Équilibré), 2 (Précis)
        """
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=complexity,
            min_detection_confidence=detection_con,
            min_tracking_confidence=track_con
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.results = None

    def find_pose(self, img, draw=True):
        """Détecte la pose et dessine les repères si nécessaire."""
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.pose.process(img_rgb)

        if self.results.pose_landmarks and draw:
            self.mp_draw.draw_landmarks(
                img, self.results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                self.mp_draw.DrawingSpec(color=(245, 117, 66), thickness=2, circle_radius=2),
                self.mp_draw.DrawingSpec(color=(245, 66, 230), thickness=2, circle_radius=2)
            )
        return img

    def get_positions(self, img):
        """Récupère tous les points sous forme de dictionnaire pour un accès rapide."""
        lm_list = {}
        if self.results.pose_landmarks:
            h, w, _ = img.shape
            for id, lm in enumerate(self.results.pose_landmarks.landmark):
                # On stocke les coordonnées en pixels ET les coordonnées normalisées (0-1)
                lm_list[id] = {
                    "px": (int(lm.x * w), int(lm.y * h)),
                    "norm": (lm.x, lm.y),
                    "vis": lm.visibility  # Confiance de l'IA sur ce point
                }
        return lm_list

    def calculate_angle(self, lms, p1, p2, p3):
        """Calcule l'angle entre trois points (ex: épaule, coude, poignet)."""
        if p1 in lms and p2 in lms and p3 in lms:
            # Extraction des coordonnées x, y
            x1, y1 = lms[p1]["px"]
            x2, y2 = lms[p2]["px"]
            x3, y3 = lms[p3]["px"]

            angle = math.degrees(math.atan2(y3 - y2, x3 - x2) -
                                 math.atan2(y1 - y2, x1 - x2))
            angle = abs(angle)
            if angle > 180:
                angle = 360 - angle
            return angle
        return 0

    def get_distance_ratio(self, lms, p1, p2, ref_dist_points=(11, 23)):
        """
        Calcule une distance normalisée pour que le score ne change pas
        si l'utilisateur s'éloigne ou se rapproche de la caméra.
        """
        if p1 in lms and p2 in lms:
            # Distance entre les points demandés
            d = math.hypot(lms[p2]["px"][0] - lms[p1]["px"][0],
                           lms[p2]["px"][1] - lms[p1]["px"][1])

            # Distance de référence (ex: longueur du buste entre épaule et hanche)
            ref = math.hypot(lms[ref_dist_points[1]]["px"][0] - lms[ref_dist_points[0]]["px"][0],
                             lms[ref_dist_points[1]]["px"][1] - lms[ref_dist_points[0]]["px"][1])

            return (d / ref) * 100 if ref != 0 else 0
        return 0


# --- TEST RAPIDE DU MODULE ---
if __name__ == "__main__":
    cap = cv2.VideoCapture(0)  # Test avec webcam
    engine = PoseEngine()

    while cap.isOpened():
        success, frame = cap.read()
        if not success: break

        frame = engine.find_pose(frame)
        positions = engine.get_positions(frame)

        if positions:
            # Exemple : Calcul de l'angle du bras droit (12, 14, 16)
            angle = engine.calculate_angle(positions, 12, 14, 16)
            cv2.putText(frame, f"Angle: {int(angle)}", (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        cv2.imshow("Test PoseEngine", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()