-- Database schema for Smart Waste Tracker
-- Written in standard (ANSI) SQL wherever possible.

CREATE TABLE IF NOT EXISTS reports (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    location    VARCHAR(120) NOT NULL,
    waste_type  VARCHAR(20)  NOT NULL
                CHECK (waste_type IN ('Plastic', 'Organic', 'E-waste', 'Hazardous', 'Mixed')),
    description VARCHAR(500),
    priority    VARCHAR(10)  NOT NULL DEFAULT 'Medium'
                CHECK (priority IN ('Low', 'Medium', 'High')),
    status      VARCHAR(20)  NOT NULL DEFAULT 'Reported'
                CHECK (status IN ('Reported', 'In Progress', 'Resolved')),
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_reports_status ON reports (status);
CREATE INDEX IF NOT EXISTS idx_reports_waste_type ON reports (waste_type);
