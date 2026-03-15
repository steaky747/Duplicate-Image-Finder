using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace DuplicateFinder.Domain.Models;

public record MediaFile(string FullPath, string RootPath)
{
    public string RelativePath => Path.GetRelativePath(RootPath, FullPath);
    public string Extension => Path.GetExtension(FullPath).ToLower();
    public string FileName => Path.GetFileName(FullPath);
}

public class DuplicateGroup
{
    public string HashValue { get; }
    public List<MediaFile> Files { get; } = new();

    public DuplicateGroup(string hashValue)
    {
        HashValue = hashValue;
    }

    public void SortFiles()
    {
        // Priority: shortest path length, then alphabetical
        var sorted = Files.OrderBy(f => f.FullPath.Length).ThenBy(f => f.FullPath).ToList();
        Files.Clear();
        Files.AddRange(sorted);
    }

    public MediaFile? Original => Files.FirstOrDefault();
    public IEnumerable<MediaFile> Duplicates => Files.Skip(1);
}
