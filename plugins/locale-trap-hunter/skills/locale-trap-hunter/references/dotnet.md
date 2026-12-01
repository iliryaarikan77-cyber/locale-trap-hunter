# C# / .NET

`CultureInfo.CurrentCulture` comes from the OS user/thread. Turkish Windows servers,
an ASP.NET request-localization middleware that sets the culture per request, or a
`Thread.CurrentCulture` assignment anywhere in the process all change the APIs below.

## Traps and fixes

| Code | Under tr-TR | Identifier / machine fix | Turkish-text fix |
|---|---|---|---|
| `s.ToUpper()` / `s.ToLower()` | `"file"` → `"FİLE"`, `"TITLE"` → `"tıtle"` | `ToUpperInvariant()` / `ToLowerInvariant()` | `ToUpper(Tr)` |
| `string.Compare(a, b, true)`, `StringComparison.CurrentCultureIgnoreCase` | `"FILE"` ≠ `"file"` | `StringComparison.OrdinalIgnoreCase` | `Tr.CompareInfo.Compare(a, b, CompareOptions.IgnoreCase)` |
| `new Dictionary<string,T>(StringComparer.CurrentCultureIgnoreCase)` | keys miss | `StringComparer.OrdinalIgnoreCase` | — |
| `s.StartsWith("x")`, `EndsWith`, `IndexOf(string)` | culture-sensitive matching | add `StringComparison.Ordinal` | — |
| `double.Parse(s)`, `decimal.TryParse(s, out d)`, `Convert.ToDouble(s)` | `"3.14"` → `314` (dot = group separator) | `CultureInfo.InvariantCulture` | `Tr` for typed input |
| `x.ToString("F2")`, `$"{x:N2}"`, `string.Format("{0:0.00}", x)` | `"3,14"` | `x.ToString("F2", CultureInfo.InvariantCulture)`; `FormattableString.Invariant($"...")` | `Tr` for display |
| `DateTime.Parse(s)` | day/month order, month names | `DateTime.ParseExact(s, fmt, CultureInfo.InvariantCulture)` | `Tr` |

`static readonly CultureInfo Tr = CultureInfo.GetCultureInfo("tr-TR");`

Already safe: `string.Equals(a, b)` (ordinal), `==`, `Contains(string)` (ordinal),
`Enum.Parse(type, s, ignoreCase: true)` (ordinal-ish, culture-independent),
`int.Parse` for plain digits.

Note: interpolated strings `$"{price}"` format with the current culture too. When the result
goes into JSON/SQL/URLs/logs that are parsed later, use `FormattableString.Invariant` or
`string.Create(CultureInfo.InvariantCulture, $"...")` (.NET 6+).

## The CI blind spot

`<InvariantGlobalization>true</InvariantGlobalization>` in the csproj or
`DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1` (default in many Alpine/chiseled Docker images)
makes **every** culture behave like the invariant culture. Tests pass in the container,
then the same binary breaks on a Turkish Windows server. If you see either setting, say so
in the report: the tests are not exercising Turkish behaviour at all.

## Proving the fix

```csharp
[Fact]
public void HeaderLookupSurvivesTurkishCulture()
{
    var saved = (CultureInfo.CurrentCulture, CultureInfo.CurrentUICulture);
    try
    {
        CultureInfo.CurrentCulture = CultureInfo.CurrentUICulture = new CultureInfo("tr-TR");
        Assert.True(Headers.IsContentType("CONTENT-TYPE"));
        Assert.Equal("3.14", Price.ForApi(3.14m));
    }
    finally { (CultureInfo.CurrentCulture, CultureInfo.CurrentUICulture) = saved; }
}
```

(The test only means something when invariant globalization is off.)

## Preventing regressions

Enable these analyzers as warnings/errors in `.editorconfig`:
CA1304 (specify CultureInfo), CA1305 (specify IFormatProvider), CA1307/CA1310 (specify
StringComparison), CA1309 (use ordinal), CA1311 (specify a culture or use an invariant
version of ToUpper/ToLower).

```ini
[*.cs]
dotnet_diagnostic.CA1304.severity = warning
dotnet_diagnostic.CA1305.severity = warning
dotnet_diagnostic.CA1309.severity = warning
dotnet_diagnostic.CA1310.severity = warning
dotnet_diagnostic.CA1311.severity = warning
```
