using System.Reflection;
using System.Text.Json;
using PKHeX.Core;

// Phase 5, lot 5c-2 : Sword/Shield Max Raid dens. Encounters.cs keeps public scalars only, so MinRank, MaxRank and NestIndex (non-public in PKHeX)
// were missing from encounters_8.json : this dump keeps every instance field (public or not) of the nest tables, one file nests_8.json.
public static class Nests {
  static object Scalar(object v) {
    if (v == null) return null;
    var t = v.GetType();
    if (t.IsEnum) return v.ToString();
    if (t.IsPrimitive || v is string) return v;
    if (v is Moveset ms) return new[] { (int)ms.Move1, ms.Move2, ms.Move3, ms.Move4 };
    return null;
  }
  public static void Run(string outDir) {
    var rows = new List<object>();
    var tbl = typeof(Encounters8Nest);
    foreach (var name in new[] { "Nest_SW", "Nest_SH", "Crystal_SWSH", "DynAdv_SWSH", "Dist_SW", "Dist_SH" }) {
      var arr = (Array)tbl.GetField(name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
      int i = 0;
      foreach (var o in arr) {
        var d = new SortedDictionary<string, object>(StringComparer.Ordinal);
        d["_table"] = name; d["_index"] = i++; d["_type"] = o.GetType().Name;
        for (var t = o.GetType(); t != null && t != typeof(object); t = t.BaseType)
          foreach (var f in t.GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly)) {
            var n = f.Name.StartsWith("<") ? f.Name.Substring(1, f.Name.IndexOf('>') - 1) : f.Name;
            try { var s = Scalar(f.GetValue(o)); if (s != null) d[n] = s; } catch { }
          }
        rows.Add(new Dictionary<string, object>(d));
      }
    }
    File.WriteAllText(Path.Combine(outDir, "nests_8.json"), JsonSerializer.Serialize(rows));
  }
}
