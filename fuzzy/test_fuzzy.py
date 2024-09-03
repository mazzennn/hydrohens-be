from fuzzy_logic import calculate_potability  # Gantilah dengan nama file module Anda

def test_calculate_potability():
    # Kasus uji pertama
    ph = 7
    solids = 100
    turbidity = 4
    result = calculate_potability(ph, solids, turbidity)
    print(f"Potability for pH={ph}, Solids={solids}, Turbidity={turbidity}: {result}")
    assert 0 <= result <= 100  # Contoh assert, sesuaikan dengan rentang yang diharapkan

    # Kasus uji kedua
    ph = 8.0
    solids = 100
    turbidity = 1
    result = calculate_potability(ph, solids, turbidity)
    print(f"Potability for pH={ph}, Solids={solids}, Turbidity={turbidity}: {result}")
    assert 0 <= result <= 100  # Sesuaikan dengan kondisi yang diharapkan

    # Tambahkan lebih banyak kasus uji sesuai kebutuhan
    ph = 9.0
    solids = 300.0
    turbidity = 1.0
    result = calculate_potability(ph, solids, turbidity)
    print(f"Potability for pH={ph}, Solids={solids}, Turbidity={turbidity}: {result}")
    assert 0 <= result <= 100  # Sesuaikan dengan kondisi yang diharapkan
    
        # Kasus uji dengan nilai-nilai yang diharapkan menghasilkan potabilitas tertentu
    test_cases = [
        # Test case format: (pH, Solids, Turbidity, Expected_Potability_Range)
        (4.5, 100, 2, 'not_potable'),   # pH Asam, Solids Rendah, Turbidity Sedang
        (6.0, 1000, 8, 'not_potable'),  # pH Netral, Solids Sedang, Turbidity Tinggi
        (7.5, 300, 3, 'moderate'),      # pH Agak Basa, Solids Sedang, Turbidity Rendah
        (8.0, 200, 2, 'potable'),      # pH Agak Basa, Solids Rendah, Turbidity Rendah
        (9.0, 100, 1, 'not_potable'),       # pH Basa, Solids Rendah, Turbidity Rendah
        (6.5, 500, 5, 'moderate'),      # pH Netral, Solids Sedang, Turbidity Sedang
        (5.5, 700, 6, 'not_potable'),   # pH Agak Asam, Solids Sedang, Turbidity Sedang
        (8.5, 1500, 7, 'not_potable'),  # pH Agak Basa, Solids Tinggi, Turbidity Sedang
        (7.0, 250, 9, 'not_potable'),      # pH Netral, Solids Rendah, Turbidity Tinggi
        (6.0, 50, 2, 'potable'),        # pH Netral, Solids Rendah, Turbidity Rendah
        (4.0, 600, 3, 'not_potable')    # pH Asam, Solids Sedang, Turbidity Rendah
    ]
    
    for i, (ph, solids, turbidity, expected) in enumerate(test_cases):
        result = calculate_potability(ph, solids, turbidity)
        print(f"Test case {i + 1}: pH={ph}, Solids={solids}, Turbidity={turbidity}")
        print(f"Calculated Potability: {result}, Expected: {expected}")

        # Sesuaikan batasan di bawah ini dengan rentang nilai potabilitas yang diharapkan
        if expected == 'not_potable':
            assert 0 <= result < 4  # Misal, nilai potabilitas untuk 'not_potable' antara 0 dan 4
        elif expected == 'moderate':
            assert 4 <= result < 7  # Misal, nilai potabilitas untuk 'moderate' antara 4 dan 7
        elif expected == 'potable':
            assert 7 <= result <= 10  # Misal, nilai potabilitas untuk 'potable' antara 7 dan 10

if __name__ == "__main__":
    test_calculate_potability()
