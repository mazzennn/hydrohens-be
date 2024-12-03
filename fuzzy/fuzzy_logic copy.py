import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# Definisikan variabel input dan output
ph = ctrl.Antecedent(np.arange(0, 14, 0.1), 'ph')
solids = ctrl.Antecedent(np.arange(0, 3000, 1), 'solids')
turbidity = ctrl.Antecedent(np.arange(0, 10, 0.1), 'turbidity')
potability = ctrl.Consequent(np.arange(0, 11, 0.1), 'potability')

# Definisikan fungsi keanggotaan untuk pH
ph['acidic'] = fuzz.trapmf(ph.universe, [0, 0, 5, 6])  # Asam
ph['slightly_acidic'] = fuzz.trimf(ph.universe, [5, 6, 7])  # Agak Asam
ph['neutral'] = fuzz.trimf(ph.universe, [6, 7, 8])  # Netral
ph['slightly_basic'] = fuzz.trimf(ph.universe, [7, 8, 9])  # Agak Basa
ph['basic'] = fuzz.trapmf(ph.universe, [8, 9, 14, 14])  # Basa

# Definisikan fungsi keanggotaan untuk Solids
solids['low'] = fuzz.trimf(solids.universe, [0, 0, 500])  # Rendah
solids['medium'] = fuzz.trimf(solids.universe, [500, 1000, 1500])  # Sedang
solids['high'] = fuzz.trapmf(solids.universe, [1000, 1500, 3000, 3000])  # Tinggi

# Definisikan fungsi keanggotaan untuk Turbidity
turbidity['low'] = fuzz.trapmf(turbidity.universe, [0, 0, 2, 5])  # Rendah
turbidity['medium'] = fuzz.trimf(turbidity.universe, [2, 5, 8])  # Sedang
turbidity['high'] = fuzz.trapmf(turbidity.universe, [5, 8, 10, 10])  # Tinggi

# Definisikan fungsi keanggotaan untuk Potability
potability['not_potable'] = fuzz.trapmf(potability.universe, [0, 0, 3, 5])  # Not Potable
potability['moderate'] = fuzz.trimf(potability.universe, [3, 5, 7])  # Moderate
potability['potable'] = fuzz.trapmf(potability.universe, [5, 7, 10, 10])  # Potable

# List untuk menyimpan aturan fuzzy
rules = []

# Aturan untuk `not_potable`
rules.append(ctrl.Rule(
    (ph['acidic'] | ph['basic']) |
    (ph['slightly_acidic'] & (solids['high'] | turbidity['high'])) |
    (ph['slightly_basic'] & (solids['high'] | turbidity['high'])) |
    (ph['neutral'] & (solids['high'] | turbidity['high'])),
    potability['not_potable']))

# Aturan untuk `moderate`
rules.append(ctrl.Rule(
    (ph['slightly_acidic'] | ph['slightly_basic'] | ph['neutral']) &
    (solids['medium'] | turbidity['medium']) |
    (ph['neutral'] & turbidity['high']),
    potability['moderate']))

# Aturan untuk `potable`
rules.append(ctrl.Rule(
    ph['neutral'] & solids['low'] & (turbidity['low'] | turbidity['medium']),
    potability['potable']))

# Aturan tambahan untuk `moderate` dengan `slightly_basic`
rules.append(ctrl.Rule(ph['slightly_basic'] & solids['low'] & turbidity['low'], potability['potable']))

# Aturan tambahan untuk `moderate` dengan `slightly_acidic`
rules.append(ctrl.Rule(ph['slightly_acidic'] & solids['low'] & turbidity['low'], potability['potable']))

# Menggabungkan aturan ke dalam sistem kontrol fuzzy
potability_ctrl = ctrl.ControlSystem(rules)
potability_sim = ctrl.ControlSystemSimulation(potability_ctrl)

# Fungsi untuk menghitung potabilitas
def calculate_potability(ph_value, solids_value, turbidity_value):
    potability_sim.input['ph'] = ph_value
    potability_sim.input['solids'] = solids_value
    potability_sim.input['turbidity'] = turbidity_value
    potability_sim.compute()
    return potability_sim.output['potability']
