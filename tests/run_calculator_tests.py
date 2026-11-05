import sys
import os
from pathlib import Path
from decimal import Decimal

# Add root folder to sys.path so 'apps' can be resolved
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from apps.clinical.calculators import ClinicalCalculator

def run_tests():
    print("==> Executing Standalone Clinical Calculator Unit Test Suite...")
    
    # 1. LDL Friedewald
    ldl = ClinicalCalculator.calculate_ldl(Decimal("200.0"), Decimal("50.0"), Decimal("150.0"))
    assert ldl == Decimal("120.0"), f"Expected 120.0, got {ldl}"
    print("✔ Friedewald LDL equation test passed: 120.0 mg/dL")

    # 2. Mentzer Index
    mentzer = ClinicalCalculator.calculate_mentzer_index(Decimal("80.0"), Decimal("5.0"))
    assert mentzer == Decimal("16.00"), f"Expected 16.00, got {mentzer}"
    print("✔ Mentzer Index test passed: 16.00 (Iron deficiency pattern)")

    # 3. ANC Calculation
    anc = ClinicalCalculator.calculate_anc(Decimal("8.4"), Decimal("62.0"))
    assert anc == Decimal("5208"), f"Expected 5208, got {anc}"
    print("✔ Absolute Neutrophil Count (ANC) test passed: 5,208 / uL")

    # 4. eGFR CKD-EPI Calculation
    egfr = ClinicalCalculator.calculate_egfr(Decimal("0.9"), 38, "M")
    assert egfr > Decimal("90.0"), f"Expected > 90, got {egfr}"
    print(f"✔ eGFR 2021 CKD-EPI test passed: {egfr} mL/min/1.73m^2")

    # 5. Exception Check
    try:
        ClinicalCalculator.calculate_ldl(Decimal("250.0"), Decimal("40.0"), Decimal("450.0"))
        assert False, "Should have raised exception for TG >= 400"
    except ValueError as e:
        print(f"✔ High Triglycerides (>400) safety exception caught: {e}")

    print("==> ALL CLINICAL CALCULATOR ALGORITHMS VERIFIED SUCCESSFULLY!")

if __name__ == '__main__':
    run_tests()
