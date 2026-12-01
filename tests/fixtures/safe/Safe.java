import java.text.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

class Safe {
    static final Locale TR = Locale.forLanguageTag("tr-TR");
    LogLevel parse(String s) { return LogLevel.valueOf(s.toUpperCase(Locale.ROOT)); }
    String name(String s) { return s.toUpperCase(TR); }
    String price(double d) { return String.format(Locale.ROOT, "%.2f", d); }
    String label(String s) { return String.format("Hello %s, you have %d items", s, 3); }
    double read(Scanner sc) { sc.useLocale(Locale.ROOT); return Double.parseDouble(sc.next()); }
    NumberFormat nf = NumberFormat.getInstance(Locale.ROOT);
    DecimalFormat df = new DecimalFormat("#,##0.00", DecimalFormatSymbols.getInstance(Locale.ROOT));
    SimpleDateFormat iso = new SimpleDateFormat("yyyy-MM-dd");
    DateTimeFormatter f = DateTimeFormatter.ofPattern("dd MMM yyyy", Locale.ENGLISH);
    // s.toUpperCase() in a comment is ignored
    String legacy(String s) { return s.toUpperCase(); } // locale-ok: hex digits only
}
