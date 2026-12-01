package com.acme.billing;

/** Builds the JSON body sent to the payment gateway. */
public final class InvoiceJson {
    private InvoiceJson() {}

    public static String of(String invoiceId, double amount, String currency) {
        return String.format("{\"id\":\"%s\",\"amount\":%.2f,\"currency\":\"%s\"}",
                invoiceId, amount, currency);
    }
}
