// Verifies the .NET claims made in references/dotnet.md.
// Run (.NET 10 file-based app):  dotnet run tests/claims/claims.cs
// Requires ICU (InvariantGlobalization off), which is the default on GitHub's ubuntu runners.
using System;
using System.Collections.Generic;
using System.Globalization;

var tr = CultureInfo.GetCultureInfo("tr-TR");
CultureInfo.CurrentCulture = tr;
CultureInfo.CurrentUICulture = tr;
int failures = 0;

void Check(string claim, object actual, object expected)
{
    bool ok = Equals(actual, expected);
    if (!ok) failures++;
    Console.WriteLine(FormattableString.Invariant($"{(ok ? "PASS" : "FAIL")}  {claim}  (got: {actual})"));
}

// casing
Check("\"file\".ToUpper() == \"FİLE\"", "file".ToUpper(), "FİLE");
Check("\"TITLE\".ToLower() == \"tıtle\"", "TITLE".ToLower(), "tıtle");
Check("\"FILE\".ToLower() == \"fıle\"", "FILE".ToLower(), "fıle");
Check("ToUpperInvariant() == \"FILE\"", "file".ToUpperInvariant(), "FILE");
Check("string.Compare(\"FILE\", \"file\", true) != 0", string.Compare("FILE", "file", true) != 0, true);
Check("OrdinalIgnoreCase equal", string.Equals("FILE", "file", StringComparison.OrdinalIgnoreCase), true);
var d = new Dictionary<string, int>(StringComparer.CurrentCultureIgnoreCase) { ["ID"] = 1 };
Check("CurrentCultureIgnoreCase dictionary misses \"id\"", d.ContainsKey("id"), false);
Check("Enum.Parse(ignoreCase) works under tr-TR", Enum.Parse<DayOfWeek>("friday", true), DayOfWeek.Friday);

// numbers
Check("double.Parse(\"3.14\") == 314", double.Parse("3.14"), 314d);
Check("double.Parse(\"3,14\") == 3.14", double.Parse("3,14"), 3.14);
Check("double.Parse(InvariantCulture)", double.Parse("3.14", CultureInfo.InvariantCulture), 3.14);
Check("3.5.ToString(\"F2\") == \"3,50\"", 3.5.ToString("F2"), "3,50");
Check("ToString(\"F2\", Invariant) == \"3.50\"", 3.5.ToString("F2", CultureInfo.InvariantCulture), "3.50");
double x = 41.0082;
Check("interpolation uses current culture", $"{x}", "41,0082");
Check("FormattableString.Invariant", FormattableString.Invariant($"{x}"), "41.0082");

Console.WriteLine(failures == 0 ? "ALL .NET CLAIMS HOLD" : $"{failures} .NET CLAIM(S) FAILED");
return failures == 0 ? 0 : 1;
