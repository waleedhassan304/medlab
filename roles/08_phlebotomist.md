# Phlebotomist / Sample Collector — Complete System Flow

## Who Is This Role?
The Phlebotomist collects blood and other biological samples from patients, either at the lab facility or at the patient's home/office (mobile collection). Their interface is mobile-first and focused on sample collection, chain of custody, and GPS-tracked home visits.

---

## Login Flow
1. Login via mobile app (iOS/Android) or web browser
2. Employee ID + Password + OTP
3. Select shift: confirm they are starting their assigned shift
4. For home collection: enable GPS location sharing (mandatory)
5. Land on Phlebotomist Dashboard

---

## What They CAN Do

### 1. Phlebotomist Dashboard
- Today's assignment list:
  - In-lab collections: patients waiting at the facility
  - Home collection appointments: scheduled visits with addresses and time windows
- Current status: On Duty / On Route / At Patient / Break
- Shift stats: samples collected today, pending visits

### 2. In-Lab Sample Collection
- Receive patient at collection room
- Scan or enter patient MR number / accession number
- System displays: patient name, tests ordered, required tube types and volumes
- Confirm patient identity (name + DOB verbal confirmation)
- Collect sample → mark as collected in system
- Apply pre-printed barcode labels to tubes
- Record collection time (auto-timestamp)
- Note any collection difficulties (difficult vein, patient fainted, etc.)
- Hand sample to lab reception or directly to accessioning bench

### 3. Home Collection Workflow
- View scheduled home visits on map with optimized route
- Navigate to patient address (in-app map navigation)
- Patient receives real-time GPS tracking of phlebotomist's location
- On arrival: check in at patient location (GPS-verified)
- Confirm patient identity
- Collect sample following same protocol as in-lab
- Mark collection complete → system notifies lab and patient
- Cold-chain compliance: log sample storage condition during transport (temperature)
- Return to lab: hand over samples with chain of custody documentation

### 4. Sample Condition Logging
- Record sample condition at collection:
  - Acceptable
  - Difficult collection (multiple attempts)
  - Patient refused specific tube
  - Insufficient volume collected
- Any issues flagged immediately to lab admin

### 5. Shift Summary
- End of shift: total samples collected, home visits completed, any incidents
- Clock out via app

---

## What They CANNOT Do
- Access test results or clinical data
- Modify patient records beyond collection notes
- Access financial or billing information
- View other phlebotomists' assignments
- Access lab operational dashboards

---

## Scalability Considerations
- Mobile app works offline: collection data queued and synced when connectivity restored
- GPS tracking uses background location services with battery optimization
- Route optimization uses Google Maps / OpenStreetMap API for efficient home visit scheduling
- Cold-chain logging integrates with IoT temperature sensors in sample transport bags
