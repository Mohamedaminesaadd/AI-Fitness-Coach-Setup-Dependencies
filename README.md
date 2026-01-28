🏋️‍♂️ AI Fitness Coach – Setup & Dependencies
📌 Prérequis
🐍 Version de Python (IMPORTANT)

MediaPipe ne fonctionne pas avec toutes les versions de Python.

✅ Version recommandée : Python 3.10
❌ Python 3.11+ → non supporté par MediaPipe

Vérifier la version installée :

python --version

📦 Bibliothèques utilisées
Bibliothèque	Rôle
mediapipe	Détection de pose (landmarks du corps)
opencv-python	Capture vidéo & affichage
numpy	Calculs numériques
scikit-fuzzy	Logique floue pour évaluer la qualité
pyttsx3	Feedback vocal
math / time	Calculs et gestion du temps
📥 Installation des dépendances
1️⃣ Créer un environnement virtuel (recommandé)
python -m venv venv


Activer l’environnement :

Windows :

venv\Scripts\activate


Linux / Mac :

source venv/bin/activate

2️⃣ Installer les bibliothèques
pip install mediapipe opencv-python numpy scikit-fuzzy pyttsx3


⚠️ Si l’installation de MediaPipe échoue :

pip install mediapipe==0.10.9

📁 Structure du projet (exemple)
AI-Fitness-Coach/
│
├── pose_engine.py          # Extraction des landmarks & angles
├── coach_logic.py          # Logique floue (FuzzyCoach)
├── exercise_bridge.py      # Gestion du Glute Bridge
├── main_bridge.py          # Analyse temps réel
│
├── requirements.txt
└── README.md

📄 Fichier requirements.txt (optionnel mais recommandé)
python==3.10
mediapipe==0.10.9
opencv-python
numpy
scikit-fuzzy
pyttsx3


Installation rapide via requirements.txt :

pip install -r requirements.txt

▶️ Lancer le projet
python main_coach.py