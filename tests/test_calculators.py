from decimal import Decimal
import pytest
from apps.clinical.calculators import ClinicalCalculator

def test_friedewald_ldl_calculation():
    """
    Test LDL = Total Cholesterol - HDL - (Triglycerides / 5)
    Values: Total Chol = 200, HDL = 50, Triglycerides = 150
    Expected LDL = 200 - 50 - (150/5) = 200 - 50 - 30 = 120.0 mg/dL
    """
    total_chol = Decimal("200.0")
    hdl = Decimal("50.0")
    triglycerides = Decimal("150.0")
    ldl = ClinicalCalculator.calculate_ldl(total_chol, hdl, triglycerides)
    assert ldl == Decimal("120.0")

def test_friedewald_ldl_high_triglycerides_exception():
    """
    Test that Triglycerides >= 400 mg/dL triggers an exception
    requiring direct measurement.
    """
    with pytest.raises(ValueError, match="Triglycerides >= 400 mg/dL"):
        ClinicalCalculator.calculate_ldl(Decimal("250.0"), Decimal("40.0"), Decimal("450.0"))

def test_mentzer_index_calculation():
    """
    Test Mentzer Index = MCV / RBC
    Values: MCV = 80.0 fL, RBC = 5.0 x10^6/uL
    Expected Index = 80.0 / 5.0 = 16.00 (Suggestive of Iron Deficiency > 13)
    """
    mcv = Decimal("80.0")
    rbc = Decimal("5.0")
    index = ClinicalCalculator.calculate_mentzer_index(mcv, rbc)
    assert index == Decimal("16.00")

def test_anc_calculation():
    """
    Test Absolute Neutrophil Count:
    WBC = 8.4 (10^3/uL), Neutrophils = 62%
    Expected ANC = 8.4 * 0.62 * 1000 = 5208 / uL
    """
    wbc = Decimal("8.4")
    neutrophils = Decimal("62.0")
    anc = ClinicalCalculator.calculate_anc(wbc, neutrophils)
    assert anc == Decimal("5208")

def test_egfr_male_calculation():
    """
    Test 2021 CKD-EPI equation for Male, Age 38, Creatinine 0.9 mg/dL.
    Scr/0.9 = 1.0 -> egfr should be approximately 100+ mL/min/1.73m^2.
    """
    egfr = ClinicalCalculator.calculate_egfr(Decimal("0.9"), 38, "M")
    assert egfr > Decimal("90.0")

