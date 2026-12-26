from decimal import Decimal
from typing import Dict, Any, List

try:
    from django.utils import timezone
    from apps.clinical.models import Specimen, Result, DiagnosticOrder
    from apps.catalog.models import Analyte, ReferenceInterval
    DJANGO_AVAILABLE = True
except ImportError:
    DJANGO_AVAILABLE = False

class HL7MessageParser:
    """
    HL7 v2.x / ASTM Inbound Observation Result (ORU^R01) Parser.
    Implements Page 5 Specification:
    Parses analyzer data streams (Sysmex XN-1000, Roche Cobas 6000, Abbott Architect),
    matches sample barcodes (OBR segments) and analyte observations (OBX segments),
    evaluates reference intervals, and automatically updates the technician's pending worklist.
    """

    @classmethod
    def parse_oru_r01(cls, raw_hl7_text: str) -> Dict[str, Any]:
        lines = [line.strip() for line in raw_hl7_text.strip().split('\n') if line.strip()]
        
        parsed_data = {
            "msh": {},
            "pid": {},
            "obr": {},
            "obx_segments": []
        }

        for line in lines:
            fields = line.split('|')
            segment_type = fields[0].upper()

            if segment_type == 'MSH':
                parsed_data["msh"] = {
                    "sending_app": fields[2] if len(fields) > 2 else "",
                    "sending_facility": fields[3] if len(fields) > 3 else "",
                    "message_type": fields[8] if len(fields) > 8 else "",
                    "message_id": fields[9] if len(fields) > 9 else "",
                }
            elif segment_type == 'PID':
                parsed_data["pid"] = {
                    "patient_id": fields[3] if len(fields) > 3 else "",
                    "patient_name": fields[5] if len(fields) > 5 else "",
                }
            elif segment_type == 'OBR':
                parsed_data["obr"] = {
                    "placer_order": fields[2] if len(fields) > 2 else "",
                    "filler_order": fields[3] if len(fields) > 3 else "",
                    "specimen_barcode": fields[2] if len(fields) > 2 else "",
                    "test_code": fields[4] if len(fields) > 4 else "",
                }
            elif segment_type == 'OBX':
                # Example: OBX|1|NM|718-7^Hemoglobin^LN||14.2|g/dL|13.5-17.5|N|||F
                test_identifier = fields[3] if len(fields) > 3 else ""
                code_parts = test_identifier.split('^')
                loinc_or_code = code_parts[0]
                test_name = code_parts[1] if len(code_parts) > 1 else ""

                value = fields[5] if len(fields) > 5 else ""
                unit = fields[6] if len(fields) > 6 else ""
                ref_range = fields[7] if len(fields) > 7 else ""
                abnormal_flag = fields[8] if len(fields) > 8 else "N"

                parsed_data["obx_segments"].append({
                    "code": loinc_or_code,
                    "name": test_name,
                    "value": value,
                    "unit": unit,
                    "ref_range": ref_range,
                    "abnormal_flag": abnormal_flag
                })

        return parsed_data

    @classmethod
    def ingest_hl7_message(cls, raw_hl7_text: str) -> Dict[str, Any]:
        """
        Parses and records HL7 observation data into database models.
        """
        if not DJANGO_AVAILABLE:
            return {"status": "ERROR", "message": "Django database models not loaded in standalone mode."}

        data = cls.parse_oru_r01(raw_hl7_text)
        barcode = data["obr"].get("specimen_barcode", "")
        
        # Match Specimen by barcode
        specimen = Specimen.objects.filter(barcode=barcode).first()
        if not specimen:
            # Try finding specimen through linked order
            order_num = data["obr"].get("placer_order", "")
            order = DiagnosticOrder.objects.filter(order_number=order_num).first()
            if order:
                specimen = order.specimens.filter(parent__isnull=True).exclude(status='REJECTED').first()

        results_created = 0
        results_updated = 0
        skipped = []
        if specimen and (specimen.status == 'REJECTED' or specimen.order.status in ('VERIFIED', 'DELIVERED', 'CANCELLED')):
            skipped.append(f'{specimen.barcode} is {specimen.status} on a {specimen.order.status} order')
            specimen = None

        if specimen:
            for item in data["obx_segments"]:
                # Lookup Analyte by LOINC or code
                analyte = Analyte.objects.filter(loinc_code=item["code"]).first() or \
                          Analyte.objects.filter(code=item["code"]).first()

                if analyte:
                    try:
                        num_val = Decimal(item["value"])
                    except Exception:
                        num_val = None

                    is_abnormal = item["abnormal_flag"].upper() in ['H', 'L', 'A', 'HIGH', 'LOW']

                    res = Result.objects.filter(specimen=specimen, analyte=analyte).first()
                    if res and res.verified_at:
                        skipped.append(f'{analyte.code} already signed')
                        continue
                    created = res is None
                    res = res or Result(specimen=specimen, analyte=analyte)
                    res.measured_value = str(item["value"])[:100]
                    res.numeric_value = num_val
                    res.unit = item["unit"] or analyte.unit
                    res.reference_range_display = item["ref_range"]
                    res.is_abnormal = is_abnormal
                    if num_val is not None:  # same reference, critical and delta rules as manual entry
                        from apps.clinical import result_rules
                        for k, v in result_rules.classify(res, num_val).items():
                            setattr(res, k, v)
                        delta = result_rules.delta_against_previous(res, num_val)
                        if delta and delta.get('failed'):
                            res.delta_flag = True
                    res.save()
                    if created:
                        results_created += 1
                    else:
                        results_updated += 1

        return {
            "status": "PROCESSED",
            "specimen_found": bool(specimen),
            "specimen_barcode": barcode,
            "results_created": results_created,
            "results_updated": results_updated,
            "segments_parsed": len(data["obx_segments"]),
            "skipped": skipped,
        }
