-- Portfolio demo database migration.
-- Run only after confirming there are no duplicate appointments:
-- SELECT doctor_id, appointment_date, appointment_time, COUNT(*) FROM appointments
-- WHERE doctor_id IS NOT NULL GROUP BY doctor_id, appointment_date, appointment_time
-- HAVING COUNT(*) > 1;

ALTER TABLE appointments
ADD UNIQUE INDEX uq_appointments_doctor_slot
    (doctor_id, appointment_date, appointment_time);
