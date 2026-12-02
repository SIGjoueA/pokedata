using System.Text.Json;
using PKHeX.Core;

// Phase 5 (battle mechanics): game text that has no place in names.json. Nature names in the 10 languages, as stored in the games.
static class Battle {
  public static void Run(string outDir) {
    var langs = new[] { "ja", "en", "fr", "de", "it", "es", "es-419", "ko", "zh-Hans", "zh-Hant" };
    var natures = new Dictionary<string, string[]>();
    foreach (var l in langs) natures[l] = GameInfo.GetStrings(l).natures.ToArray();
    File.WriteAllText(Path.Combine(outDir, "natures.json"), JsonSerializer.Serialize(natures));
    Console.WriteLine("natures ok");
  }
}
