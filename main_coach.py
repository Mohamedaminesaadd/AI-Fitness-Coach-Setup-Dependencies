import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import cv2
from PIL import Image, ImageTk
import threading
import time
import pyttsx3
import numpy as np
import datetime
from datetime import datetime, timedelta
import json
import os

from pose_engine import PoseEngine
from coach_logic import FuzzyCoach
from exercise_manager import ExerciseManager
from exercise_bridge import ExerciseManagerBridge


class WorkoutPlan:
    def __init__(self):
        self.plans = {
            "Débutant": {
                "squat": {"sets": 3, "reps": 10, "rest": 60},
                "pushup": {"sets": 3, "reps": 5, "rest": 60},
                "bridge": {"sets": 3, "reps": 10, "rest": 45}
            },
            "Intermédiaire": {
                "squat": {"sets": 4, "reps": 15, "rest": 45},
                "pushup": {"sets": 4, "reps": 10, "rest": 45},
                "legraise": {"sets": 3, "reps": 12, "rest": 30},
                "bridge": {"sets": 3, "reps": 15, "rest": 30}
            },
            "Avancé": {
                "squat": {"sets": 5, "reps": 20, "rest": 30},
                "pushup": {"sets": 5, "reps": 15, "rest": 30},
                "legraise": {"sets": 4, "reps": 15, "rest": 20},
                "bridge": {"sets": 4, "reps": 20, "rest": 20}
            }
        }


class SportyAICoachApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🏋️‍♂️ AI Sport Coach - Votre Coach Personnel")
        self.root.geometry("1400x800")

        # Style sportif - couleurs vertes
        self.colors = {
            "primary": "#1DB954",  # Vert sportif
            "secondary": "#2E7D32",
            "dark": "#1B5E20",
            "light": "#C8E6C9",
            "accent": "#FF9800",
            "background": "#F1F8E9",
            "card": "#FFFFFF"
        }

        # Configuration du style
        self.configure_styles()

        # Initialisation de la voix
        self.engine_voice = pyttsx3.init()
        self.engine_voice.setProperty("rate", 160)

        # Variables d'état
        self.cap = None
        self.is_running = False
        self.is_workout_active = False
        self.current_exercise = None
        self.current_manager = None
        self.workout_plan = WorkoutPlan()
        self.selected_plan = None
        self.current_workout = []
        self.current_set = 1
        self.current_exercise_index = 0
        self.rest_timer = None
        self.total_workout_time = 0
        self.start_time = None

        # Statistiques
        self.stats = {
            "total_workouts": 0,
            "total_reps": 0,
            "best_score": 0,
            "workout_history": []
        }

        # Dictionnaire des exercices
        self.exercises = {
            "squat": {"name": "Squat", "id": "1", "class": ExerciseManager, "params": (100, 155),
                      "p_main": [24, 26, 28], "p_align": [12, 24, 28], "icon": "🏋️‍♂️"},
            "pushup": {"name": "Push-up", "id": "2", "class": ExerciseManager, "params": (75, 160),
                       "p_main": [12, 14, 16], "p_align": [12, 24, 28], "icon": "💪"},
            "legraise": {"name": "Leg Raise", "id": "3", "class": ExerciseManager, "params": (90, 130),
                         "p_main": [12, 24, 26], "p_align": None, "icon": "🦵"},
            "bridge": {"name": "Glute Bridge", "id": "4", "class": ExerciseManagerBridge, "params": (15, 60),
                       "p_main": [24, 26, 28], "p_align": None, "icon": "🍑"}
        }

        self.load_stats()
        self.setup_ui()

    def configure_styles(self):
        """Configure les styles pour l'interface sportive"""
        style = ttk.Style()

        # Thème par défaut
        style.theme_use('clam')

        # Configuration des couleurs
        style.configure('Title.TLabel',
                        font=('Arial', 24, 'bold'),
                        background=self.colors['background'],
                        foreground=self.colors['dark'])

        style.configure('Card.TFrame',
                        background=self.colors['card'],
                        relief='raised',
                        borderwidth=2)

        style.configure('Green.TButton',
                        font=('Arial', 11, 'bold'),
                        background=self.colors['primary'],
                        foreground='white',
                        borderwidth=0,
                        focuscolor='none')

        style.map('Green.TButton',
                  background=[('active', self.colors['secondary']),
                              ('pressed', self.colors['dark'])])

        style.configure('Exercise.TButton',
                        font=('Arial', 10),
                        background=self.colors['light'],
                        foreground=self.colors['dark'],
                        borderwidth=1)

        style.configure('Stats.TLabel',
                        font=('Arial', 9),
                        background=self.colors['background'],
                        foreground=self.colors['dark'])

        style.configure('Timer.TLabel',
                        font=('Arial', 48, 'bold'),
                        background=self.colors['background'],
                        foreground=self.colors['primary'])

    def setup_ui(self):
        # Configuration du fond
        self.root.configure(bg=self.colors['background'])

        # Header
        header_frame = ttk.Frame(self.root, style='Card.TFrame')
        header_frame.pack(fill=tk.X, padx=20, pady=(20, 10))

        # Logo et titre
        title_frame = ttk.Frame(header_frame)
        title_frame.pack(fill=tk.X, padx=20, pady=10)

        ttk.Label(title_frame, text="🏋️‍♂️ AI SPORT COACH",
                  style='Title.TLabel').pack(side=tk.LEFT)

        # Date du jour
        today = datetime.now().strftime("%A %d %B %Y")
        ttk.Label(title_frame, text=today,
                  font=('Arial', 12),
                  background=self.colors['card'],
                  foreground=self.colors['secondary']).pack(side=tk.RIGHT)

        # Frame principal
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Colonne gauche - Plan d'entraînement
        left_frame = ttk.LabelFrame(main_frame, text="📋 QUOI FAIRE AUJOURD'HUI ?",
                                    padding=20, style='Card.TFrame')
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.setup_workout_plan_ui(left_frame)

        # Colonne centrale - Contrôles et statistiques
        center_frame = ttk.Frame(main_frame)
        center_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=10)

        self.setup_controls_ui(center_frame)
        self.setup_stats_ui(center_frame)

        # Colonne droite - Vidéo
        right_frame = ttk.LabelFrame(main_frame, text="🎥 VUE ENTRAÎNEMENT",
                                     padding=10, style='Card.TFrame')
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.setup_video_ui(right_frame)

    def setup_workout_plan_ui(self, parent):
        """Configure l'interface du plan d'entraînement"""

        # Sélection du niveau
        level_frame = ttk.Frame(parent)
        level_frame.pack(fill=tk.X, pady=(0, 20))

        ttk.Label(level_frame, text="Niveau:",
                  font=('Arial', 11, 'bold')).pack(anchor=tk.W, pady=(0, 10))

        self.level_var = tk.StringVar(value="Intermédiaire")

        for level in ["Débutant", "Intermédiaire", "Avancé"]:
            ttk.Radiobutton(level_frame, text=level, variable=self.level_var,
                            value=level, style='Exercise.TButton').pack(side=tk.LEFT, padx=5)

        # Plan détaillé
        self.plan_text = tk.Text(parent, height=12, width=40,
                                 font=('Arial', 10),
                                 bg=self.colors['light'],
                                 relief='flat',
                                 padx=10, pady=10)
        self.plan_text.pack(fill=tk.BOTH, expand=True, pady=(0, 20))

        # Boutons de plan
        plan_buttons_frame = ttk.Frame(parent)
        plan_buttons_frame.pack(fill=tk.X)

        ttk.Button(plan_buttons_frame, text="🔄 Générer Plan",
                   command=self.generate_plan,
                   style='Green.TButton').pack(side=tk.LEFT, padx=5)

        ttk.Button(plan_buttons_frame, text="▶ Démarrer Entraînement",
                   command=self.start_workout,
                   style='Green.TButton').pack(side=tk.LEFT, padx=5)

        # Timer de repos
        timer_frame = ttk.LabelFrame(parent, text="⏱️ TEMPS DE REPOS", padding=10)
        timer_frame.pack(fill=tk.X, pady=(20, 0))

        self.rest_time_label = ttk.Label(timer_frame, text="--:--",
                                         style='Timer.TLabel')
        self.rest_time_label.pack()

        self.rest_status_label = ttk.Label(timer_frame, text="Prêt à commencer",
                                           font=('Arial', 10),
                                           background=self.colors['light'])
        self.rest_status_label.pack()

    def setup_controls_ui(self, parent):
        """Configure l'interface des contrôles"""
        controls_frame = ttk.LabelFrame(parent, text="🎮 CONTRÔLES",
                                        padding=15, style='Card.TFrame')
        controls_frame.pack(fill=tk.X, pady=(0, 20))

        # Sélection d'exercice
        ttk.Label(controls_frame, text="Exercice actuel:",
                  font=('Arial', 11, 'bold')).pack(anchor=tk.W, pady=(0, 10))

        self.exercise_var = tk.StringVar()
        exercise_combo = ttk.Combobox(controls_frame,
                                      textvariable=self.exercise_var,
                                      values=[ex["name"] for ex in self.exercises.values()],
                                      state='readonly',
                                      font=('Arial', 10))
        exercise_combo.pack(fill=tk.X, pady=(0, 20))
        exercise_combo.bind('<<ComboboxSelected>>', self.on_exercise_selected)

        # Boutons de contrôle
        control_buttons_frame = ttk.Frame(controls_frame)
        control_buttons_frame.pack(fill=tk.X)

        ttk.Button(control_buttons_frame, text="▶ Démarrer",
                   command=self.start_webcam,
                   style='Green.TButton').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        ttk.Button(control_buttons_frame, text="⏸ Pause",
                   command=self.pause_webcam,
                   style='Green.TButton').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        ttk.Button(control_buttons_frame, text="⏹ Arrêter",
                   command=self.stop_webcam,
                   style='Green.TButton').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        # Paramètres
        settings_frame = ttk.LabelFrame(controls_frame, text="⚙️ PARAMÈTRES", padding=10)
        settings_frame.pack(fill=tk.X, pady=(20, 0))

        self.voice_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="🔊 Voix",
                        variable=self.voice_var,
                        style='Exercise.TButton').pack(anchor=tk.W, pady=5)
    def setup_stats_ui(self, parent):
        """Configure l'interface des statistiques"""
        stats_frame = ttk.LabelFrame(parent, text="📊 STATISTIQUES",
                                     padding=15, style='Card.TFrame')
        stats_frame.pack(fill=tk.BOTH, expand=True)

        # Statistiques en temps réel
        self.stats_labels = {}

        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.BOTH, expand=True)

        stats_data = [
            ("Exercice:", "exercise_stats", "Aucun"),
            ("Répétitions:", "rep_stats", "0"),
            ("Score:", "score_stats", "0%"),
            ("Séries:", "set_stats", "0/0"),
            ("Temps:", "time_stats", "00:00")
        ]

        for i, (label, key, default) in enumerate(stats_data):
            frame = ttk.Frame(stats_grid)
            frame.grid(row=i, column=0, sticky='ew', pady=5)

            ttk.Label(frame, text=label,
                      font=('Arial', 10, 'bold'),
                      width=12, anchor='w').pack(side=tk.LEFT)

            self.stats_labels[key] = ttk.Label(frame, text=default,
                                               font=('Arial', 10),
                                               foreground=self.colors['primary'])
            self.stats_labels[key].pack(side=tk.LEFT)

        # Progression
        ttk.Label(stats_frame, text="Progression:",
                  font=('Arial', 11, 'bold')).pack(anchor=tk.W, pady=(20, 10))

        self.progress_bar = ttk.Progressbar(stats_frame,
                                            length=200,
                                            mode='determinate',
                                            style='green.Horizontal.TProgressbar')
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))

        # Feedback
        self.feedback_label = ttk.Label(stats_frame,
                                        text="💪 Prêt à commencer votre séance!",
                                        font=('Arial', 10, 'italic'),
                                        wraplength=250)
        self.feedback_label.pack(fill=tk.X, pady=(10, 0))

    def setup_video_ui(self, parent):
        """Configure l'interface vidéo"""
        self.video_label = tk.Label(parent,
                                    text="🎯 Connectez votre caméra",
                                    font=('Arial', 14),
                                    bg='black',
                                    fg='white',
                                    relief='sunken')
        self.video_label.pack(fill=tk.BOTH, expand=True)

        # Overlay d'informations
        info_frame = ttk.Frame(parent)
        info_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(info_frame, text="Tips: Gardez le dos droit et contrôlez le mouvement",
                  font=('Arial', 8),
                  foreground=self.colors['secondary']).pack(side=tk.LEFT)

    def generate_plan(self):
        """Génère un plan d'entraînement basé sur le niveau"""
        level = self.level_var.get()
        plan = self.workout_plan.plans[level]

        self.plan_text.delete(1.0, tk.END)

        self.plan_text.insert(tk.END, f"📋 PLAN {level.upper()} - {datetime.now().strftime('%d/%m/%Y')}\n")
        self.plan_text.insert(tk.END, "=" * 40 + "\n\n")

        self.current_workout = []
        total_time = 0

        for ex_key, details in plan.items():
            if ex_key in self.exercises:
                ex = self.exercises[ex_key]
                sets = details["sets"]
                reps = details["reps"]
                rest = details["rest"]

                self.current_workout.append({
                    "exercise": ex_key,
                    "name": ex["name"],
                    "sets": sets,
                    "reps": reps,
                    "rest": rest,
                    "completed_sets": 0,
                    "completed_reps": 0
                })

                ex_time = (reps * 2 * sets) + (rest * (sets - 1))
                total_time += ex_time

                self.plan_text.insert(tk.END, f"{ex['icon']} {ex['name']}\n")
                self.plan_text.insert(tk.END, f"   • Séries: {sets} x {reps} répétitions\n")
                self.plan_text.insert(tk.END, f"   • Repos: {rest} secondes entre les séries\n\n")

        self.plan_text.insert(tk.END, f"⏱️ Durée estimée: {total_time // 60} minutes\n")
        self.plan_text.insert(tk.END, f"🔥 Calories estimées: {len(self.current_workout) * 50} kcal\n")

        self.selected_plan = plan
        self.current_exercise_index = 0
        self.current_set = 1

        messagebox.showinfo("Plan Généré", f"Plan {level} généré avec succès!")

    def start_workout(self):
        """Démarre l'entraînement complet"""
        if not self.current_workout:
            messagebox.showwarning("Attention", "Veuillez d'abord générer un plan!")
            return

        self.is_workout_active = True
        self.start_time = time.time()
        self.current_exercise_index = 0
        self.current_set = 1

        # Démarrer le premier exercice
        self.start_next_exercise()

    def start_next_exercise(self):
        """Passe à l'exercice suivant dans le plan"""
        if self.current_exercise_index >= len(self.current_workout):
            self.finish_workout()
            return

        workout = self.current_workout[self.current_exercise_index]
        ex_key = workout["exercise"]

        if ex_key in self.exercises:
            self.start_exercise(self.exercises[ex_key]["name"], self.exercises[ex_key])
            self.speak(
                f"Préparez-vous pour {workout['sets']} séries de {workout['reps']} {self.exercises[ex_key]['name']}")

            # Mettre à jour les statistiques
            self.stats_labels["exercise_stats"].config(text=self.exercises[ex_key]["name"])
            self.stats_labels["set_stats"].config(text=f"{self.current_set}/{workout['sets']}")

            # Mettre à jour la progression
            total_sets = sum(w["sets"] for w in self.current_workout)
            completed_sets = sum(w["completed_sets"] for w in self.current_workout[:self.current_exercise_index])
            progress = int((completed_sets / total_sets) * 100)
            self.progress_bar['value'] = progress

    def start_exercise(self, name, details):
        """Démarre un exercice spécifique"""
        if self.is_running:
            self.stop_webcam()

        self.current_exercise = name
        self.current_manager = details

        # Mettre à jour l'interface
        self.exercise_var.set(name)
        self.feedback_label.config(text=f"💪 Commencez les {name}!")

        # Si l'entraînement est actif, démarrer automatiquement la webcam
        if self.is_workout_active:
            self.start_webcam()

    def start_webcam(self):
        """Démarre la webcam et l'analyse"""
        if not self.current_exercise:
            messagebox.showerror("Erreur", "Veuillez d'abord sélectionner un exercice")
            return

        if self.is_running:
            return

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Erreur", "Impossible d'ouvrir la webcam")
            return

        self.is_running = True
        threading.Thread(target=self.process_video, daemon=True).start()

        self.feedback_label.config(text="🎯 Analyse en cours...")

    def process_video(self):
        """Traite le flux vidéo"""
        # Cette méthode reste similaire à votre version précédente
        # Mais avec des mises à jour pour gérer le plan d'entraînement
        details = self.current_manager
        pose = PoseEngine(complexity=1)
        brain = FuzzyCoach()

        # Créer le gestionnaire d'exercice
        if details['class'] == ExerciseManager:
            manager = details['class'](*details['params'])
        else:
            manager = details['class'](*details['params'])

        # Initialiser les variables de traitement
        baseline = None
        last_y = None
        last_warn = 0
        current_workout = None

        # Trouver l'exercice actuel dans le plan
        for workout in self.current_workout:
            if workout["name"] == self.current_exercise:
                current_workout = workout
                break

        while self.is_running and self.cap:
            ret, frame = self.cap.read()
            if not ret:
                break

            # Traitement de l'image
            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (640, 480))

            frame = pose.find_pose(frame, draw=True)
            lms = pose.get_positions(frame)

            # Logique de traitement d'exercice (identique à votre code)
            if lms and details['id'] == "4":
                # Glute Bridge
                bassin_y = lms[24]["px"][1]
                if baseline is None:
                    baseline = bassin_y

                elev = baseline - bassin_y
                align = abs(lms[26]["px"][0] - lms[28]["px"][0])

                rep_done = manager.update_bridge(elev, align, 0, brain)

                if align > 30 and time.time() - last_warn > 3:
                    self.speak("Gaine et aligne les jambes")
                    last_warn = time.time()

            elif lms:
                # Autres exercices
                p_main = details['p_main']
                p_align = details['p_align']

                angle = pose.calculate_angle(lms, *p_main)

                if details['id'] == "3":
                    # Leg Raise
                    y1 = (lms[11]["px"][1] + lms[12]["px"][1]) / 2
                    y2 = (lms[23]["px"][1] + lms[24]["px"][1]) / 2
                    align = abs(y1 - y2)
                else:
                    angle_body = pose.calculate_angle(lms, *p_align)
                    align = abs(180 - angle_body)

                y = lms[p_main[0]]["px"][1]
                stab = abs(y - (last_y if last_y else y))
                last_y = y

                rep_done = manager.update(angle, align, stab, brain)

            if lms:
                # Mise à jour des statistiques
                self.root.after(0, self.update_stats,
                                manager.count, manager.last_score)

                if rep_done and current_workout:
                    self.speak(str(manager.count))
                    current_workout["completed_reps"] += 1

                    # Vérifier si la série est terminée
                    if current_workout["completed_reps"] >= current_workout["reps"]:
                        current_workout["completed_sets"] += 1
                        current_workout["completed_reps"] = 0

                        # Vérifier si toutes les séries sont terminées
                        if current_workout["completed_sets"] >= current_workout["sets"]:
                            # Passer à l'exercice suivant
                            self.current_exercise_index += 1
                            self.root.after(0, self.start_next_exercise)
                        else:
                            # Débuter le repos
                            self.start_rest_period(current_workout["rest"])

                # HUD visuel
                color = (0, 255, 0) if manager.last_score > 70 else (0, 255, 255)
                if manager.last_score < 40:
                    color = (0, 0, 255)

                cv2.rectangle(frame, (20, 20), (300, 150), (30, 30, 30), -1)
                cv2.putText(frame, f"{self.current_exercise}",
                            (40, 60), cv2.FONT_HERSHEY_DUPLEX, 0.8, (255, 255, 255), 2)
                cv2.putText(frame, f"Reps: {manager.count}",
                            (40, 100), cv2.FONT_HERSHEY_DUPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"Score: {int(manager.last_score)}%",
                            (40, 140), cv2.FONT_HERSHEY_DUPLEX, 0.7, color, 2)

                # Afficher la progression du plan
                if current_workout:
                    cv2.putText(frame, f"Serie: {current_workout['completed_sets'] + 1}/{current_workout['sets']}",
                                (20, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Conversion pour affichage Tkinter
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            imgtk = ImageTk.PhotoImage(image=img)

            # Mise à jour de l'affichage
            self.root.after(0, self.update_video, imgtk)

            time.sleep(0.03)

        if not self.is_workout_active:
            self.stop_webcam()

    def start_rest_period(self, seconds):
        """Démarre une période de repos"""
        self.pause_webcam()

        def countdown(remaining):
            if remaining > 0:
                mins, secs = divmod(remaining, 60)
                time_str = f"{mins:02d}:{secs:02d}"
                self.rest_time_label.config(text=time_str)
                self.rest_status_label.config(text=f"Repos - Prochaine série dans...")
                self.root.after(1000, countdown, remaining - 1)
            else:
                self.rest_time_label.config(text="--:--")
                self.rest_status_label.config(text="Prêt à continuer!")
                self.speak("Repos terminé, préparez-vous!")
                time.sleep(1)
                self.start_webcam()

        countdown(seconds)

    def update_stats(self, count, score):
        """Met à jour les statistiques affichées"""
        self.stats_labels["rep_stats"].config(text=str(count))
        self.stats_labels["score_stats"].config(text=f"{int(score)}%")

        # Mettre à jour le temps
        if self.start_time:
            elapsed = int(time.time() - self.start_time)
            mins, secs = divmod(elapsed, 60)
            self.stats_labels["time_stats"].config(text=f"{mins:02d}:{secs:02d}")

        # Feedback basé sur le score
        if score > 70:
            feedback = "Excellent! Forme parfaite! 💪"
        elif score > 40:
            feedback = "Bien! Continuez comme ça! 👍"
        else:
            feedback = "Attention à votre posture! ⚠️"

        self.feedback_label.config(text=feedback)

    def update_video(self, img):
        """Met à jour l'image vidéo"""
        self.video_label.configure(image=img)
        self.video_label.image = img

    def finish_workout(self):
        """Termine l'entraînement et affiche les résultats"""
        self.is_workout_active = False
        self.stop_webcam()

        total_reps = sum(w["completed_reps"] for w in self.current_workout)
        total_sets = sum(w["completed_sets"] for w in self.current_workout)

        # Mettre à jour les statistiques
        self.stats["total_workouts"] += 1
        self.stats["total_reps"] += total_reps

        workout_data = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "plan": self.level_var.get(),
            "exercises": self.current_workout,
            "total_reps": total_reps,
            "total_sets": total_sets,
            "duration": int(time.time() - self.start_time) if self.start_time else 0
        }
        self.stats["workout_history"].append(workout_data)

        self.save_stats()

        # Afficher les résultats
        messagebox.showinfo("🎉 Entraînement Terminé!",
                            f"Félicitations! Vous avez terminé votre séance!\n\n"
                            f"📊 Statistiques:\n"
                            f"• Répétitions totales: {total_reps}\n"
                            f"• Séries complétées: {total_sets}\n"
                            f"• Temps total: {workout_data['duration'] // 60} minutes\n\n"
                            f"💪 Continuez comme ça!")

        self.speak("Félicitations! Entraînement terminé avec succès!")

    def speak(self, text):
        """Parle le texte si la voix est activée"""
        if self.voice_var.get():
            self.engine_voice.say(text)
            self.engine_voice.runAndWait()

    def pause_webcam(self):
        """Met en pause l'analyse"""
        self.is_running = False

    def stop_webcam(self):
        """Arrête complètement la webcam"""
        self.is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None

        self.video_label.config(image='')
        self.video_label.configure(text="🎯 Connectez votre caméra",
                                   font=('Arial', 14),
                                   bg='black',
                                   fg='white')

    def on_exercise_selected(self, event):
        """Gère la sélection d'un exercice"""
        selected = self.exercise_var.get()
        for ex_key, ex_data in self.exercises.items():
            if ex_data["name"] == selected:
                self.start_exercise(selected, ex_data)
                break

    def load_stats(self):
        try:
            if os.path.exists("workout_stats.json"):
                with open("workout_stats.json", "r") as f:
                    self.stats = json.load(f)
        except:
            pass

    def save_stats(self):
        """Sauvegarde les statistiques dans un fichier"""
        try:
            with open("workout_stats.json", "w") as f:
                json.dump(self.stats, f, indent=2)
        except:
            pass

    def on_closing(self):
        """Gère la fermeture de l'application"""
        self.stop_webcam()
        self.save_stats()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SportyAICoachApp(root)

    # Gérer la fermeture proprement
    root.protocol("WM_DELETE_WINDOW", app.on_closing)

    # Générer un plan par défaut
    root.after(1000, app.generate_plan)

    root.mainloop()