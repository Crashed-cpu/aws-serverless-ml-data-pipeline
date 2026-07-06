-- Schema for the RDS (MySQL-compatible) database used by the pipeline.
-- Run this once against your RDS instance before deploying the Lambda functions.

CREATE TABLE IF NOT EXISTS job_metadata (
    job_id       VARCHAR(36) PRIMARY KEY,
    source_key   VARCHAR(512) NOT NULL,
    rows_before  INT NOT NULL,
    rows_after   INT NOT NULL,
    cols_before  INT NOT NULL,
    cols_after   INT NOT NULL,
    status       VARCHAR(32) NOT NULL DEFAULT 'PROCESSED',
    created_at   DATETIME NOT NULL,
    INDEX idx_status (status)
);
