using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using DuplicateFinder.Domain.Models;

namespace DuplicateFinder.Application.Interfaces;

public interface IHashingStrategy
{
    Task<string?> CalculateHashAsync(string filePath, CancellationToken ct = default);
}

public interface IFileSystemService
{
    IEnumerable<MediaFile> ListFiles(IEnumerable<string> rootPaths, HashSet<string> extensions);
    void MoveFile(string source, string destination);
    void DeleteFile(string path);
    void OpenFile(string path);
}

public interface ILoggerService
{
    Task LogAsync(string operation, string content);
}
