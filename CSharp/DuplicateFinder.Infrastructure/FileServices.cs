using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Diagnostics;
using DuplicateFinder.Application.Interfaces;
using DuplicateFinder.Domain.Models;

namespace DuplicateFinder.Infrastructure.Services;

public class LocalFileSystemService : IFileSystemService
{
    public IEnumerable<MediaFile> ListFiles(IEnumerable<string> rootPaths, HashSet<string> extensions)
    {
        var allFiles = new List<MediaFile>();
        foreach (var root in rootPaths)
        {
            if (!Directory.Exists(root)) continue;

            var dirInfo = new DirectoryInfo(root);
            var files = dirInfo.EnumerateFiles("*.*", SearchOption.AllDirectories)
                .Where(f => extensions.Contains(f.Extension.ToLower()))
                .Select(f => new MediaFile(f.FullName, root));
            
            allFiles.AddRange(files);
        }
        return allFiles.OrderBy(f => f.FullPath);
    }

    public void MoveFile(string source, string destination)
    {
        var destDir = Path.GetDirectoryName(destination);
        if (destDir != null) Directory.CreateDirectory(destDir);

        var finalDest = destination;
        int counter = 1;
        while (File.Exists(finalDest))
        {
            var dir = Path.GetDirectoryName(destination);
            var name = Path.GetFileNameWithoutExtension(destination);
            var ext = Path.GetExtension(destination);
            finalDest = Path.Combine(dir!, $"{name}_{counter}{ext}");
            counter++;
        }

        File.Move(source, finalDest);
    }

    public void DeleteFile(string path) => File.Delete(path);

    public void OpenFile(string path)
    {
        Process.Start(new ProcessStartInfo(path) { UseShellExecute = true });
    }
}

public class FileLoggerService : ILoggerService
{
    private readonly string _logDir;

    public FileLoggerService(string logDir)
    {
        _logDir = logDir;
        Directory.CreateDirectory(_logDir);
    }

    public async Task LogAsync(string operation, string content)
    {
        var timestamp = DateTime.Now.ToString("yyyyMMdd_HHmmss");
        var fileName = $"{timestamp}_{operation}.txt";
        var path = Path.Combine(_logDir, fileName);
        await File.WriteAllTextAsync(path, content);
    }
}
