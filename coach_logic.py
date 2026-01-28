import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

class FuzzyCoach:
    def __init__(self):
        # 1. Définition des Variables (Entrées)
        # Amplitude : 0 à 100%
        self.amplitude = ctrl.Antecedent(np.arange(0, 101, 1), 'amplitude')
        # Alignement : Erreur d'angle ou de distance (0 à 200)
        self.alignement = ctrl.Antecedent(np.arange(0, 201, 1), 'alignement')
        # Stabilité : Variation de pixel (0 à 20)
        self.stabilite = ctrl.Antecedent(np.arange(0, 21, 1), 'stabilite')

        self.qualite = ctrl.Consequent(np.arange(0, 101, 1), 'qualite')

        self._setup_membership_functions()
        self._setup_rules()

        self.system = ctrl.ControlSystem(self.rules)
        self.simulation = ctrl.ControlSystemSimulation(self.system)

    def _setup_membership_functions(self):
        # Amplitude : 100% = mouvement complet (bras pliés ou jambes à 90°)
        self.amplitude['incomplete'] = fuzz.trimf(self.amplitude.universe, [0, 0, 60])
        self.amplitude['correcte'] = fuzz.trimf(self.amplitude.universe, [40, 100, 100])

        # Alignement : 0 = Parfaitement droit (180° pour le corps)
        self.alignement['bon'] = fuzz.trimf(self.alignement.universe, [0, 0, 40])
        self.alignement['moyen'] = fuzz.trimf(self.alignement.universe, [30, 80, 130])
        self.alignement['mauvais'] = fuzz.trimf(self.alignement.universe, [110, 200, 200])

        # Stabilité : plus c'est petit, plus le corps est stable
        self.stabilite['stable'] = fuzz.trimf(self.stabilite.universe, [0, 0, 7])
        self.stabilite['instable'] = fuzz.trimf(self.stabilite.universe, [5, 20, 20])

        # Qualité Finale
        self.qualite['faible'] = fuzz.trimf(self.qualite.universe, [0, 0, 45])
        self.qualite['moyenne'] = fuzz.trimf(self.qualite.universe, [35, 60, 85])
        self.qualite['bonne'] = fuzz.trimf(self.qualite.universe, [75, 100, 100])

    def _setup_rules(self):
        # Logique métier : Priorité à l'alignement pour éviter les blessures
        self.rules = [
            ctrl.Rule(self.amplitude['correcte'] & self.alignement['bon'] & self.stabilite['stable'], self.qualite['bonne']),
            ctrl.Rule(self.amplitude['correcte'] & (self.alignement['moyen'] | self.stabilite['instable']), self.qualite['moyenne']),
            ctrl.Rule(self.alignement['mauvais'], self.qualite['faible']), # Sécurité dos/épaules
            ctrl.Rule(self.amplitude['incomplete'], self.qualite['moyenne'])
        ]

    def evaluate(self, amp, align, stab):
        try:
            self.simulation.input['amplitude'] = np.clip(amp, 0, 100)
            self.simulation.input['alignement'] = np.clip(align, 0, 200)
            self.simulation.input['stabilite'] = np.clip(stab, 0, 20)
            self.simulation.compute()
            return self.simulation.output['qualite']
        except Exception as e:
            return 0