using System;
using System.Collections.Generic;

class Bad
{
    bool IsJson(string ct) => ct.ToLower() == "application/json";                         // CS-CASE
    string Key(string k) => k.ToUpper();                                                    // CS-CASE
    bool Same(string a, string b) => string.Compare(a, b, true) == 0;                       // CS-CMP-CULTURE
    Dictionary<string, int> d = new(StringComparer.CurrentCultureIgnoreCase);               // CS-CMP-CULTURE
    double P(string s) => double.Parse(s);                                                  // CS-PARSE-NUM
    bool T(string s, out decimal v) => decimal.TryParse(s, out v);                          // CS-PARSE-NUM
    double C(string s) => Convert.ToDouble(s);                                              // CS-CONVERT-NUM
    DateTime D(string s) => DateTime.Parse(s);                                              // CS-PARSE-DATE
    string F(double x) => x.ToString("F2");                                                 // CS-TOSTRING-NUM
    bool S(string p) => p.StartsWith("/api");                                               // CS-STARTSWITH (low)
}
