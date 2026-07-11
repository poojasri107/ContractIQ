-- ============================================================
-- ContractIQ - AI Contract Risk Analyzer
-- MySQL Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS contractiq CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE contractiq;

-- ------------------------------------------------------------
-- Table: users
-- Stores registered users
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Table: contracts
-- Stores uploaded contract PDF metadata + extracted text
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS contracts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    extracted_text LONGTEXT,
    page_count INT DEFAULT 0,
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(30) DEFAULT 'uploaded', -- uploaded | analyzed | failed
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Table: analyses
-- Stores AI analysis result for a contract (one-to-one, latest wins)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analyses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    contract_id INT NOT NULL,
    summary TEXT,
    contract_type VARCHAR(150),
    key_parties JSON,
    risk_level VARCHAR(20),              -- High | Medium | Low
    risk_reason TEXT,
    important_clauses JSON,
    missing_clauses JSON,
    negotiation_suggestions JSON,
    fairness_score INT,                  -- 0-100 (from LLM)
    completeness_score INT,              -- 0-100 (from LLM)
    trust_score INT,                     -- 0-100 (computed)
    trust_reasons JSON,
    trust_suggestions JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (contract_id) REFERENCES contracts(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Table: chat_messages
-- Stores contract-scoped AI chat history
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    contract_id INT NOT NULL,
    user_id INT NOT NULL,
    role VARCHAR(20) NOT NULL,   -- user | assistant
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (contract_id) REFERENCES contracts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- Helpful indexes
-- ------------------------------------------------------------
CREATE INDEX idx_contracts_user ON contracts(user_id);
CREATE INDEX idx_analyses_contract ON analyses(contract_id);
CREATE INDEX idx_chat_contract ON chat_messages(contract_id);
