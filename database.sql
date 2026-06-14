-- =====================================================================================
-- SYSTEM: NCRB AI Core (Crime Data Analysis & Prediction System)
-- FILE: database.sql 
-- PURPOSE: Schema initialization, optimization indexes, and user credential seeding
-- INSTRUCTIONS: Run this script ONCE in MySQL Workbench to initialize the environment.
-- =====================================================================================

CREATE DATABASE IF NOT EXISTS crimedb;
USE crimedb;

-- -------------------------------------------------------------------------------------
-- [1] ENVIRONMENT RESET
-- Dropping tables in reverse dependency order to prevent Foreign Key constraint errors
-- -------------------------------------------------------------------------------------
DROP TABLE IF EXISTS predictions;
DROP TABLE IF EXISTS crimes;
DROP TABLE IF EXISTS users;


-- -------------------------------------------------------------------------------------
-- [2] ACCESS CONTROL (users)
-- Stores administrator and student login credentials
-- -------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    username   VARCHAR(50) UNIQUE NOT NULL,
    password   VARCHAR(100) NOT NULL, 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Seed default testing accounts
INSERT IGNORE INTO users (username, password) VALUES ('admin', 'admin123');
INSERT IGNORE INTO users (username, password) VALUES ('student', 'pass123');


-- -------------------------------------------------------------------------------------
-- [3] HISTORIC DATA WAREHOUSE (crimes)
-- Stores the complete 33-column NCRB Dataset (2001-2012)
-- -------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS crimes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    state_ut VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    year INT NOT NULL,
    
    -- Core Violent Crimes
    murder INT DEFAULT 0,
    attempt_to_murder INT DEFAULT 0,
    culpable_homicide INT DEFAULT 0,
    rape INT DEFAULT 0,
    custodial_rape INT DEFAULT 0,
    other_rape INT DEFAULT 0,
    kidnapping INT DEFAULT 0,
    kidnapping_women_girls INT DEFAULT 0,
    kidnapping_others INT DEFAULT 0,
    
    -- Property & Asset Crimes
    dacoity INT DEFAULT 0,
    preparation_for_dacoity INT DEFAULT 0,
    robbery INT DEFAULT 0,
    burglary INT DEFAULT 0,
    theft INT DEFAULT 0,
    auto_theft INT DEFAULT 0,
    other_theft INT DEFAULT 0,
    
    -- Public Order & White Collar
    riots INT DEFAULT 0,
    criminal_breach_of_trust INT DEFAULT 0,
    cheating INT DEFAULT 0,
    counterfeiting INT DEFAULT 0,
    arson INT DEFAULT 0,
    hurt INT DEFAULT 0,
    
    -- Crimes Against Women & Others
    dowry_deaths INT DEFAULT 0,
    assault_on_women INT DEFAULT 0,
    insult_to_modesty INT DEFAULT 0,
    cruelty_by_husband INT DEFAULT 0,
    importation_of_girls INT DEFAULT 0,
    causing_death_by_negligence INT DEFAULT 0,
    other_ipc_crimes INT DEFAULT 0,
    
    -- Aggregate
    total_ipc_crimes INT DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- PERFORMANCE OPTIMIZATION: Composite indexes for fast Flask dashboard rendering
CREATE INDEX idx_crimes_state ON crimes(state_ut);
CREATE INDEX idx_crimes_district ON crimes(district);
CREATE INDEX idx_crimes_year ON crimes(year);
CREATE INDEX idx_crimes_state_year ON crimes(state_ut, year);
CREATE INDEX idx_crimes_district_year ON crimes(district, year);


-- -------------------------------------------------------------------------------------
-- [4] MACHINE LEARNING LOGS (predictions)
-- Tracks inputs and AI-generated outputs for the Random Forest model
-- -------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS predictions (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    username         VARCHAR(50) NOT NULL,
    state_ut         VARCHAR(100) NOT NULL,
    district         VARCHAR(100) NOT NULL,
    year             INT NOT NULL,
    murder           INT NOT NULL,
    rape             INT NOT NULL,
    kidnapping       INT NOT NULL,
    theft            INT NOT NULL,
    total_ipc_crimes INT NOT NULL,
    predicted_risk   VARCHAR(20) NOT NULL,   
    confidence_pct   FLOAT NOT NULL,         
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- strict relational integrity to the users table
    CONSTRAINT fk_predictions_user 
        FOREIGN KEY (username) REFERENCES users(username)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- -------------------------------------------------------------------------------------
-- [5] PIPELINE VERIFICATION
-- Should return 0 immediately after running this script. 
-- Will return 8000+ after running `python load_data.py`.
-- -------------------------------------------------------------------------------------
SELECT COUNT(*) AS total_loaded_records FROM crimes;