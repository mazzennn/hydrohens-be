import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

def setup_simple_fuzzy_system():
    # Definisikan variabel input dan output
    ph = ctrl.Antecedent(np.arange(0, 14, 0.1), 'ph')
    solids = ctrl.Antecedent(np.arange(0, 3000, 1), 'solids')
    turbidity = ctrl.Antecedent(np.arange(0, 10, 0.1), 'turbidity')
    potability = ctrl.Consequent(np.arange(0, 11, 0.1), 'potability')

    # Definisikan fungsi keanggotaan
    ph['very_low'] = fuzz.trapmf(ph.universe, [0, 0, 3, 4])
    ph['low'] = fuzz.trimf(ph.universe, [3, 5, 6])
    ph['optimal'] = fuzz.trimf(ph.universe, [5, 6.5, 8])
    ph['high'] = fuzz.trimf(ph.universe, [7, 8.5, 10])
    ph['very_high'] = fuzz.trapmf(ph.universe, [9, 10, 14, 14])

    # Definisikan fungsi keanggotaan untuk Solids
    solids['low'] = fuzz.trimf(solids.universe, [0, 0, 500])
    solids['medium'] = fuzz.trimf(solids.universe, [500, 750, 1000])
    solids['high'] = fuzz.trapmf(solids.universe, [750, 1000, 1500, 1500])

    # Definisikan fungsi keanggotaan untuk Turbidity
    turbidity['low'] = fuzz.trimf(turbidity.universe, [0, 1, 2.5])
    turbidity['medium'] = fuzz.trimf(turbidity.universe, [2, 5, 7])
    turbidity['high'] = fuzz.trimf(turbidity.universe, [5, 8, 10])

    # Definisikan fungsi keanggotaan untuk Potability
    potability['not_potable'] = fuzz.trapmf(potability.universe, [0, 0, 2, 4])
    potability['moderate'] = fuzz.trimf(potability.universe, [3, 5, 7])
    potability['potable'] = fuzz.trapmf(potability.universe, [6, 8, 10, 10])

    # Definisikan aturan fuzzy
    rule1 = ctrl.Rule(ph['optimal'] & solids['low'] & turbidity['low'], potability['potable'])
    rule2 = ctrl.Rule(ph['very_low'] | ph['very_high'] & (solids['high'] | solids['medium']) & (turbidity['high'] | turbidity['medium']), potability['not_potable'])
    rule3 = ctrl.Rule((ph['low'] | ph['high']) & solids['medium'] & turbidity['medium'], potability['moderate'])
    rule4 = ctrl.Rule(ph['optimal'] & solids['medium'] & turbidity['low'], potability['potable'])
    rule5 = ctrl.Rule(ph['optimal'] & solids['low'] & turbidity['medium'], potability['potable'])
    rule6 = ctrl.Rule((ph['low'] | ph['high']) & solids['low'] & turbidity['medium'], potability['moderate'])
    rule7 = ctrl.Rule(ph['optimal'] & solids['medium'] & (turbidity['high'] | turbidity['medium']), potability['moderate'])
    rule8 = ctrl.Rule(ph['optimal'] & solids['high'] & (turbidity['medium'] | turbidity['low']), potability['moderate'])
    rule9 = ctrl.Rule(ph['optimal'] & solids['low'] & turbidity['high'], potability['moderate'])
    rule10 = ctrl.Rule(ph['optimal'] & solids['high'] & turbidity['high'], potability['not_potable'])
    rule11 = ctrl.Rule((ph['very_low'] | ph['very_high']) & solids['low'] & turbidity['low'], potability['not_potable'])
    rule12 = ctrl.Rule((ph['very_low'] | ph['very_high']) & solids['medium'] & turbidity['low'], potability['moderate'])
    rule13 = ctrl.Rule(ph['high'] & solids['high'] & (turbidity['high'] | turbidity['medium']), potability['not_potable'])
    rule14 = ctrl.Rule(ph['high'] & solids['medium'] & turbidity['high'], potability['not_potable'])

    # Membuat sistem kontrol fuzzy
    potability_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, rule5, rule6, rule7, rule8, rule9, rule10, rule11, rule12, rule13, rule14])
    return ctrl.ControlSystemSimulation(potability_ctrl)

def calculate_potability(ph, solids, turbidity):
    print(f"Input values: pH={ph}, Solids={solids}, Turbidity={turbidity}") 
    sim = setup_simple_fuzzy_system()
    sim.input['ph'] = ph
    sim.input['solids'] = solids
    sim.input['turbidity'] = turbidity
    sim.compute()
    return sim.output['potability']
