package com.acme.customer;

import java.util.Locale;

/** Display name for printed Turkish invoices: "Çağrı Işık" -> "ÇAĞRI IŞIK". */
public record CustomerName(String first, String last) {
    private static final Locale TR = Locale.forLanguageTag("tr-TR");

    public String forInvoice() {
        return (first + " " + last).toUpperCase(TR);
    }
}
