from fuzzy_logic import calculate_potability  # Gantilah dengan nama file module Anda

def test_calculate_potability():
    # Data uji: (pH, Solids, Turbidity) 
    test_data = [
    # Test cases based on your provided data
        (3.0, 1500, 8),  # Expected: not_potable
        (4.5, 1200, 6),  # Expected: not_potable
        (6.8, 800, 3),   # Expected: potable
        (7.5, 900, 3),  # Expected: potable
        (6.6, 900, 5),   # Expected: moderate
        (6.5, 950, 3),   # Expected: moderate
        (7.0, 800, 2),  # Expected: potable
        (7.5, 800, 3),   # Expected: potable
        (8.0, 500, 1),  # Expected: potable
        (8.4, 700, 4),  # Expected: potable
        (3.5, 2000, 6),  # Expected: not_potable
        (6.7, 2000, 5),  # Expected: moderate
        (7.3, 3500, 5),  # Expected: moderate
        (7.0, 2200, 5),  # Expected: potable
        (5.5, 1800, 9),  # Expected: not_potable
        (6.5, 1000, 5),  # Expected: potable
        (7.0, 900, 3),   # Expected: potable
        (5.5, 1500, 2),  # Expected: potable
        (8.0, 3500, 4),  # Expected: potable
        (7.0, 500, 3),   # Expected: not_potable
        (3.0, 4000, 9),  # Expected: not_potable
        (7.5, 950, 2),   # Expected: potable
        (7.9, 650, 2),  # Expected: potable
        (6.7, 1850, 4),  # Expected: moderate
        (3.0, 1500, 8),  # Expected: not_potable
    ]

    # Melakukan perhitungan untuk setiap data uji
    for i, (ph, solids, turbidity) in enumerate(test_data):
        result = calculate_potability(ph, solids, turbidity)
        print(f"Test case {i + 1}: pH={ph}, Solids={solids}, Turbidity={turbidity}")
        print(f"Calculated Potability: {result}")

        # Menambahkan batasan untuk potabilitas (sesuaikan dengan rentang yang diharapkan)
        if result < 4:
            print("Expected: not potable")
        elif 4 <= result < 7:
            print("Expected: moderate")
        elif result >= 7:
            print("Expected: potable")
        print("------------")

if __name__ == "__main__":
    test_calculate_potability()
