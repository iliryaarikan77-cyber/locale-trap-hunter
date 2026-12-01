using System;
using System.Collections.Generic;
using System.Globalization;

class Safe
{
    static readonly CultureInfo Tr = CultureInfo.GetCultureInfo("tr-TR");
    bool IsJson(string ct) => ct.ToLowerInvariant() == "application/json";
    string Name(string n) => n.ToUpper(Tr);
    bool Same(string a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);
    Dictionary<string, int> d = new(StringComparer.OrdinalIgnoreCase);
    double P(string s) => double.Parse(s, CultureInfo.InvariantCulture);
    bool T(string s, out decimal v) => decimal.TryParse(s, NumberStyles.Number, CultureInfo.InvariantCulture, out v);
    double C(string s) => Convert.ToDouble(s, CultureInfo.InvariantCulture);
    DateTime D(string s) => DateTime.ParseExact(s, "yyyy-MM-dd", CultureInfo.InvariantCulture);
    string F(double x) => x.ToString("F2", CultureInfo.InvariantCulture);
    bool S(string p) => p.StartsWith("/api", StringComparison.Ordinal);
}
