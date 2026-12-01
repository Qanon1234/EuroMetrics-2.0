CREATE TABLE geography (
    country_code VARCHAR(12) PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,
    region VARCHAR(20) DEFAULT NULL,
    entity_type VARCHAR(20) NOT NULL DEFAULT 'country'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE indicator (
    indicator_id INT PRIMARY KEY AUTO_INCREMENT,
    indicator_name VARCHAR(100) NOT NULL,
    unit VARCHAR(100) NOT NULL,
    description VARCHAR(255) DEFAULT NULL,
    source_dataset VARCHAR(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE observation (
    country_code VARCHAR(12) NOT NULL,
    indicator_id INT NOT NULL,
    year INT NOT NULL,
    value DECIMAL(20,6) NOT NULL,
    quality_flag VARCHAR(20) DEFAULT NULL,

    PRIMARY KEY (country_code, indicator_id, year),
    KEY indicator_id (indicator_id),

    CONSTRAINT observation_ibfk_1 FOREIGN KEY (country_code)
        REFERENCES geography(country_code),

    CONSTRAINT observation_ibfk_2 FOREIGN KEY (indicator_id)
        REFERENCES indicator(indicator_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
