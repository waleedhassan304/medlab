import sys
from pathlib import Path

# Add root folder to sys.path so 'apps' can be resolved
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from apps.clinical.hl7_engine import HL7MessageParser

def test_hl7_oru_r01_parsing():
    raw_sample = r"""
MSH|^~\&|SysmexXN|LHRMain|MedLabLIMS|LHRMain|20261105131522||ORU^R01|MSG009821|P|2.5
PID|1||MR-004521^^^MedLab^MR||Ali^Muhammad||19880412|M|||Street 14 Gulberg Lahore||03001234567
OBR|1|ORD-9821|SYS-0912|58410-2^Complete Blood Count^LN|||20261105125500|||||||||DOC-0012^Dr Asif Khan
OBX|1|NM|718-7^Hemoglobin^LN||14.2|g/dL|13.5-17.5|N|||F|||20261105131500|SYS_XN_01
OBX|2|NM|6690-2^Leukocytes^LN||8.4|10*3/uL|4.0-11.0|N|||F|||20261105131500|SYS_XN_01
OBX|3|NM|777-3^Platelets^LN||245|10*3/uL|150-450|N|||F|||20261105131500|SYS_XN_01
"""
    parsed = HL7MessageParser.parse_oru_r01(raw_sample)

    assert parsed["msh"]["sending_app"] == "SysmexXN"
    assert parsed["msh"]["message_type"] == "ORU^R01"
    assert parsed["obr"]["placer_order"] == "ORD-9821"
    assert len(parsed["obx_segments"]) == 3

    # Check Hemoglobin segment
    hgb_seg = parsed["obx_segments"][0]
    assert hgb_seg["code"] == "718-7"
    assert hgb_seg["name"] == "Hemoglobin"
    assert hgb_seg["value"] == "14.2"
    assert hgb_seg["unit"] == "g/dL"

    # Check Leukocytes
    wbc_seg = parsed["obx_segments"][1]
    assert wbc_seg["code"] == "6690-2"
    assert wbc_seg["value"] == "8.4"

    # Check Platelets
    plt_seg = parsed["obx_segments"][2]
    assert plt_seg["code"] == "777-3"
    assert plt_seg["value"] == "245"

    print("✔ HL7 v2.x ORU^R01 parser test passed successfully! (Sysmex XN-1000 3 OBX segments matched)")

if __name__ == '__main__':
    test_hl7_oru_r01_parsing()
