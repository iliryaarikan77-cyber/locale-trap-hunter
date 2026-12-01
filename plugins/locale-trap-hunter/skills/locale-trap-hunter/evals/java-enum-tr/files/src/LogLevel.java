package com.acme.logging;

public enum LogLevel {
    TRACE, DEBUG, INFO, WARN, ERROR;

    /** Parses values from application.properties, e.g. "log.level=info". */
    public static LogLevel parse(String value) {
        if (value == null || value.isBlank()) {
            return INFO;
        }
        return LogLevel.valueOf(value.trim().toUpperCase());
    }
}
