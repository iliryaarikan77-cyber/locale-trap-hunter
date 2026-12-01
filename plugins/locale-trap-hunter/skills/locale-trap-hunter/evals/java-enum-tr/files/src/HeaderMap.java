package com.acme.http;

import java.util.HashMap;
import java.util.Map;

/** Case-insensitive HTTP header storage. */
public class HeaderMap {
    private final Map<String, String> headers = new HashMap<>();

    public void put(String name, String value) {
        headers.put(name.toLowerCase(), value);
    }

    public String get(String name) {
        return headers.get(name.toLowerCase());
    }

    public boolean isJson() {
        String ct = get("Content-Type");
        return ct != null && ct.toLowerCase().startsWith("application/json");
    }
}
