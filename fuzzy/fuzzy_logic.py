import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# Definisikan variabel input dan output
ph = ctrl.Antecedent(np.arange(0, 14, 0.1), 'ph')
solids = ctrl.Antecedent(np.arange(0, 5000, 1), 'solids') 
turbidity = ctrl.Antecedent(np.arange(0, 10, 0.1), 'turbidity')
potability = ctrl.Consequent(np.arange(0, 11, 0.1), 'potability')

# Definisikan fungsi keanggotaan untuk pH
ph['acidic'] = fuzz.trapmf(ph.universe, [0, 0, 6, 6.5])  # Asam
ph['neutral'] = fuzz.trapmf(ph.universe, [6, 6.5, 8, 8.5])  # Netral
ph['basic'] = fuzz.trapmf(ph.universe, [8, 8.5, 14, 14])  # Basa

# Definisikan fungsi keanggotaan untuk Solids (mengganti TDS dengan Solids)
solids['low'] = fuzz.trapmf(solids.universe, [0, 0, 900, 1000])  # Rendah
solids['medium'] = fuzz.trapmf(solids.universe, [900, 1000, 2900, 3000])  # Sedang
solids['high'] = fuzz.trapmf(solids.universe, [2900, 3000, 4900, 5000])  # Tinggi

# Definisikan fungsi keanggotaan untuk Turbidity
turbidity['low'] = fuzz.trapmf(turbidity.universe, [0, 0, 4, 5])  # Rendah
turbidity['medium'] = fuzz.trimf(turbidity.universe, [4, 5, 6])  # Sedang
turbidity['high'] = fuzz.trapmf(turbidity.universe, [5, 6, 10, 10])  # Tinggi

# Definisikan fungsi keanggotaan untuk Potability
potability['not_potable'] = fuzz.trapmf(potability.universe, [0, 0, 3, 5])  # Not Potable
potability['moderate'] = fuzz.trimf(potability.universe, [3, 5, 7])  # Moderate
potability['potable'] = fuzz.trapmf(potability.universe, [5, 7, 10, 10])  # Potable

# List untuk menyimpan aturan fuzzy
rules = []

# **Aturan untuk `not_potable` (Rule 1-9) - pH Asam**
rules.append(ctrl.Rule(
    (ph['acidic'] & solids['low'] & turbidity['low']) |
    (ph['acidic'] & solids['low'] & turbidity['medium']) |
    (ph['acidic'] & solids['low'] & turbidity['high']) |
    (ph['acidic'] & solids['medium'] & turbidity['low']) |
    (ph['acidic'] & solids['medium'] & turbidity['medium']) |
    (ph['acidic'] & solids['medium'] & turbidity['high']) |
    (ph['acidic'] & solids['high'] & turbidity['low']) |
    (ph['acidic'] & solids['high'] & turbidity['medium']) |
    (ph['acidic'] & solids['high'] & turbidity['high']),
    potability['not_potable']))

# **Aturan untuk `potable` (Rule 10-18) - pH Netral**
rules.append(ctrl.Rule(
    (ph['neutral'] & solids['low'] & turbidity['low']),
    potability['potable']))

# **Aturan untuk `moderate` (Rule 19-27) - pH Netral**
rules.append(ctrl.Rule(
    (ph['neutral'] & solids['medium'] & turbidity['medium']) |
    (ph['neutral'] & solids['medium'] & turbidity['low']) |
    (ph['neutral'] & solids['low'] & turbidity['medium']),
    potability['moderate']))

# **Aturan untuk `moderate` (Rule 19-27) - pH Netral**
rules.append(ctrl.Rule(
    (ph['neutral'] & solids['medium'] & turbidity['high']) |
    (ph['neutral'] & solids['high'] & turbidity['low']) |
    (ph['neutral'] & solids['high'] & turbidity['high']) |
    (ph['neutral'] & solids['low'] & turbidity['high']) |
    (ph['neutral'] & solids['high'] & turbidity['medium']),
    potability['not_potable']))

# **Aturan untuk `not_potable` dengan pH Basa (Rule 19-27)**
rules.append(ctrl.Rule(
    (ph['basic'] & solids['low'] & turbidity['low']) |
    (ph['basic'] & solids['low'] & turbidity['medium']) |
    (ph['basic'] & solids['low'] & turbidity['high']) |
    (ph['basic'] & solids['medium'] & turbidity['low']) |
    (ph['basic'] & solids['medium'] & turbidity['medium']) |
    (ph['basic'] & solids['medium'] & turbidity['high']) |
    (ph['basic'] & solids['high'] & turbidity['low']) |
    (ph['basic'] & solids['high'] & turbidity['medium']) |
    (ph['basic'] & solids['high'] & turbidity['high']),
    potability['not_potable']))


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
