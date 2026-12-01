// Verifies the Java claims made in references/java-kotlin.md.
// Run (Java 11+):  java -Duser.language=tr -Duser.country=TR tests/claims/Claims.java
import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.GregorianCalendar;
import java.util.Locale;
import java.util.Scanner;

public class Claims {
    static int failures = 0;

    static void check(String claim, Object actual, Object expected) {
        boolean ok = expected.equals(actual);
        if (!ok) failures++;
        System.out.printf(Locale.ROOT, "%s  %s  (got: %s)%n", ok ? "PASS" : "FAIL", claim, actual);
    }

    public static void main(String[] args) {
        check("default locale is tr-TR", Locale.getDefault().toLanguageTag(), "tr-TR");

        // casing
        check("\"title\".toUpperCase() == \"TİTLE\"", "title".toUpperCase(), "TİTLE");
        check("\"TITLE\".toLowerCase() == \"tıtle\"", "TITLE".toLowerCase(), "tıtle");
        check("\"info\".toUpperCase(Locale.ROOT) == \"INFO\"", "info".toUpperCase(Locale.ROOT), "INFO");
        check("enum lookup breaks: \"info\".toUpperCase() != \"INFO\"", "info".toUpperCase().equals("INFO"), false);
        check("\"tıtle\".equalsIgnoreCase(\"TITLE\") is true", "tıtle".equalsIgnoreCase("TITLE"), true);
        check("toUpperCase(tr-TR) of Turkish text", "çağrı ışık ince".toUpperCase(Locale.forLanguageTag("tr-TR")), "ÇAĞRI IŞIK İNCE");

        // numbers
        check("String.format(\"%.2f\", 3.14) == \"3,14\"", String.format("%.2f", 3.14), "3,14");
        check("String.format(Locale.ROOT, \"%.2f\", 3.14) == \"3.14\"", String.format(Locale.ROOT, "%.2f", 3.14), "3.14");
        check("Scanner rejects \"3.14\"", new Scanner("3.14").hasNextDouble(), false);
        check("Scanner reads \"3,14\"", new Scanner("3,14").nextDouble(), 3.14);
        check("Double.parseDouble is locale-independent", Double.parseDouble("3.14"), 3.14);

        // dates
        Calendar dec = new GregorianCalendar(2026, Calendar.DECEMBER, 1);
        check("SimpleDateFormat(\"MMM\") gives \"Ara\"", new SimpleDateFormat("MMM").format(dec.getTime()), "Ara");
        check("SimpleDateFormat(\"MMM\", ENGLISH) gives \"Dec\"", new SimpleDateFormat("MMM", Locale.ENGLISH).format(dec.getTime()), "Dec");

        System.out.println(failures == 0 ? "ALL JAVA CLAIMS HOLD" : failures + " JAVA CLAIM(S) FAILED");
        System.exit(failures == 0 ? 0 : 1);
    }
}
