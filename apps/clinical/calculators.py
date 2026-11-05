from decimal import Decimal
import math

class ClinicalCalculator:
    """
    Standardized clinical algorithms matching laboratory specifications:
    - Friedewald Equation for LDL Cholesterol
    - eGFR (CKD-EPI 2021 race-free equation)
    - Mentzer Index for Microcytic Anemia differentiation
    - Absolute Neutrophil Count (ANC)
    - AST/ALT (De Ritis) Ratio
    """

    @staticmethod
    def calculate_ldl(total_cholesterol: Decimal, hdl: Decimal, triglycerides: Decimal) -> Decimal:
        """
        Friedewald Equation: LDL = Total Cholesterol - HDL - (Triglycerides / 5)
        Valid when Triglycerides < 400 mg/dL.
        """
        if triglycerides >= Decimal("400.0"):
            raise ValueError("Triglycerides >= 400 mg/dL: Direct LDL measurement required.")
        vldl = triglycerides / Decimal("5.0")
        ldl = total_cholesterol - hdl - vldl
        return round(ldl, 1)

    @staticmethod
    def calculate_egfr(serum_creatinine: Decimal, age_years: int, gender: str) -> Decimal:
        """
        2021 CKD-EPI Creatinine Equation (Race-Free):
        Female: eGFR = 142 * min(Scr/0.7, 1)^-0.241 * max(Scr/0.7, 1)^-1.200 * 0.9938^Age * 1.012
        Male:   eGFR = 142 * min(Scr/0.9, 1)^-0.302 * max(Scr/0.9, 1)^-1.200 * 0.9938^Age
        """
        scr = float(serum_creatinine)
        age = float(age_years)
        is_female = gender.upper() == 'F'

        kappa = 0.7 if is_female else 0.9
        alpha = -0.241 if is_female else -0.302
        gender_multiplier = 1.012 if is_female else 1.0

        min_val = min(scr / kappa, 1.0)
        max_val = max(scr / kappa, 1.0)

        egfr = 142.0 * (min_val ** alpha) * (max_val ** -1.200) * (0.9938 ** age) * gender_multiplier
        return Decimal(str(round(egfr, 1)))

    @staticmethod
    def calculate_mentzer_index(mcv: Decimal, rbc_count: Decimal) -> Decimal:
        """
        Mentzer Index = MCV / RBC
        Index < 13: Suggestive of Thalassemia Trait
        Index > 13: Suggestive of Iron Deficiency Anemia
        """
        if rbc_count <= Decimal("0.0"):
            raise ValueError("RBC count must be greater than zero.")
        index = mcv / rbc_count
        return round(index, 2)

    @staticmethod
    def calculate_anc(wbc_count: Decimal, neutrophil_percentage: Decimal) -> Decimal:
        """
        Absolute Neutrophil Count (ANC) = WBC (10^3/uL) * (Neutrophils % / 100) * 1000
        """
        anc = (wbc_count * (neutrophil_percentage / Decimal("100.0"))) * Decimal("1000.0")
        return round(anc, 0)

