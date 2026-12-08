-- MediCore fictional database schema.
-- Select or create a local database matching DB_NAME in .env before running.
-- This script contains no real patient or medical information.

CREATE TABLE IF NOT EXISTS patients (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    national_id VARCHAR(64) NOT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS doctors (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    department VARCHAR(100) NOT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS appointments (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    patient_id INT UNSIGNED NOT NULL,
    department VARCHAR(100) NOT NULL,
    doctor_id INT UNSIGNED NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    PRIMARY KEY (id),
    INDEX idx_appointments_patient (patient_id),
    INDEX idx_appointments_doctor_slot (doctor_id, appointment_date, appointment_time),
    CONSTRAINT fk_appointments_patient
        FOREIGN KEY (patient_id) REFERENCES patients (id),
    CONSTRAINT fk_appointments_doctor
        FOREIGN KEY (doctor_id) REFERENCES doctors (id)
) ENGINE=InnoDB;

-- The agent authorizes demo patient ID 1. The national ID is synthetic.
INSERT IGNORE INTO patients (id, name, national_id)
VALUES (1, 'Fictional Demo Patient', 'DEMO-ONLY-001');

-- These IDs and names are aligned with the included demonstration knowledge base.
INSERT IGNORE INTO doctors (id, name, department)
VALUES
    (1, 'Dr. Ahmed', 'Dermatology'),
    (2, 'Dr. Sara', 'Cardiology'),
    (3, 'Dr. Omar', 'Pediatrics'),
    (4, 'Dr. Lina', 'Dermatology');
