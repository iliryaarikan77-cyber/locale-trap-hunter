import java.text.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

class Bad {
    LogLevel parse(String s) { return LogLevel.valueOf(s.toUpperCase()); }          // JV-CASE
    boolean isIni(String f) { return f.toLowerCase().endsWith(".ini"); }             // JV-CASE
    String price(double d) { return String.format("%.2f TL", d); }                   // JV-FORMAT
    String total(long n) { return String.format("%,d items", n); }                   // JV-FORMAT
    double read(Scanner sc) { return sc.nextDouble(); }                              // JV-SCANNER-NUM
    NumberFormat nf = NumberFormat.getInstance();                                    // JV-NUMFMT
    DecimalFormat df = new DecimalFormat("#,##0.00");                                // JV-NUMFMT
    SimpleDateFormat http = new SimpleDateFormat("EEE, dd MMM yyyy HH:mm:ss zzz");   // JV-DATEFMT
    DateTimeFormatter f = DateTimeFormatter.ofPattern("dd MMM yyyy");                // JV-DATEFMT
}
