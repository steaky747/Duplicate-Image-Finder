using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using DuplicateFinder.Domain.Models;
using DuplicateFinder.Application.Interfaces;

namespace DuplicateFinder.Application.UseCases;

public record ScanProgress(string Status, double Percentage);

public class ScanMediaUseCase
{
    private readonly IFileSystemService _fileSystem;
    private readonly IHashingStrategy _hashing;
    private readonly ILoggerService _logger;

    private readonly HashSet<string> _extensions = new()
    {
        ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tiff", ".heic", ".heif",
        ".mov", ".mp4", ".m4v", ".avi", ".mkv"
    };

    public ScanMediaUseCase(IFileSystemService fileSystem, IHashingStrategy hashing, ILoggerService logger)
    {
        _fileSystem = fileSystem;
        _hashing = hashing;
        _logger = logger;
    }

    public async Task<List<DuplicateGroup>> ExecuteAsync(IEnumerable<string> roots, IProgress<ScanProgress>? progress = null, CancellationToken ct = default)
    {
        progress?.Report(new ScanProgress("Scanning for files...", 0));
        var mediaFiles = _fileSystem.ListFiles(roots, _extensions).ToList();

        if (!mediaFiles.Any()) return new List<DuplicateGroup>();

        var total = mediaFiles.Count;
        var duplicatesMap = new Dictionary<string, DuplicateGroup>();

        for (int i = 0; i < total; i++)
        {
            ct.ThrowIfCancellationRequested();

            var file = mediaFiles[i];
            progress?.Report(new ScanProgress($"Analyzing {i + 1}/{total}...", (double)(i + 1) / total));

            var hash = await _hashing.CalculateHashAsync(file.FullPath, ct);
            if (hash != null)
            {
                if (!duplicatesMap.ContainsKey(hash))
                    duplicatesMap[hash] = new DuplicateGroup(hash);
                duplicatesMap[hash].Files.Add(file);
            }
        }

        var results = duplicatesMap.Values
            .Where(g => g.Files.Count > 1)
            .ToList();

        foreach (var g in results) g.SortFiles();

        return results;
    }
}

public class OrganizeMediaUseCase
{
    private readonly IFileSystemService _fileSystem;
    private readonly ILoggerService _logger;

    public OrganizeMediaUseCase(IFileSystemService fileSystem, ILoggerService logger)
    {
        _fileSystem = fileSystem;
        _logger = logger;
    }

    public List<(string Source, string Destination)> MoveFiles(IEnumerable<DuplicateGroup> groups, string targetRoot)
    {
        var movedResults = new List<(string Source, string Destination)>();
        foreach (var group in groups)
        {
            foreach (var file in group.Duplicates)
            {
                var rootName = file.RootPath.Replace(":", "").Replace("\\", "_").Replace("/", "_").Trim('_');
                var destPath = Path.Combine(targetRoot, rootName, file.RelativePath);
                
                _fileSystem.MoveFile(file.FullPath, destPath);
                movedResults.Add((file.FullPath, destPath));
            }
        }
        return movedResults;
    }

    public List<string> DeleteFiles(IEnumerable<DuplicateGroup> groups)
    {
        var deletedResults = new List<string>();
        foreach (var group in groups)
        {
            foreach (var file in group.Duplicates)
            {
                _fileSystem.DeleteFile(file.FullPath);
                deletedResults.Add(file.FullPath);
            }
        }
        return deletedResults;
    }
}
