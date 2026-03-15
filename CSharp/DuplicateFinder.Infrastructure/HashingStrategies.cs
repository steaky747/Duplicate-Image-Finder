using System;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using DuplicateFinder.Application.Interfaces;
using ImageMagick;

namespace DuplicateFinder.Infrastructure.Hashing;

public class MD5HashingStrategy : IHashingStrategy
{
    public async Task<string?> CalculateHashAsync(string filePath, CancellationToken ct = default)
    {
        try
        {
            using var md5 = MD5.Create();
            using var stream = File.OpenRead(filePath);
            // stream.ReadAsync supports cancellation
            var hash = await md5.ComputeHashAsync(stream, ct);
            return BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();
        }
        catch { return null; }
    }
}

public class PHashHashingStrategy : IHashingStrategy
{
    private readonly HashSet<string> _imageExtensions = new() 
    { 
        ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif", ".tiff"
    };

    public async Task<string?> CalculateHashAsync(string filePath, CancellationToken ct = default)
    {
        var ext = Path.GetExtension(filePath).ToLower();
        if (!_imageExtensions.Contains(ext)) return null;

        try
        {
            // Task.Run supports cancellation indirectly via throwing or passing token
            return await Task.Run(() =>
            {
                ct.ThrowIfCancellationRequested();
                using var image = new MagickImage(filePath);
                
                var settings = new MagickGeometry(13, 12) { IgnoreAspectRatio = true };
                image.Resize(settings);
                image.Grayscale();
                
                using var pixels = image.GetPixelsUnsafe();
                var sb = new StringBuilder();
                
                for (int y = 0; y < 12; y++)
                {
                    ct.ThrowIfCancellationRequested();
                    for (int x = 0; x < 12; x++)
                    {
                        var current = pixels.GetPixel(x, y).ToColor()?.R ?? 0;
                        var next = pixels.GetPixel(x + 1, y).ToColor()?.R ?? 0;
                        sb.Append(current > next ? "1" : "0");
                    }
                }

                return BinaryToHex(sb.ToString());
            }, ct);
        }
        catch { return null; }
    }

    private static string BinaryToHex(string binary)
    {
        var result = new StringBuilder();
        for (int i = 0; i < binary.Length; i += 4)
        {
            var section = binary.Substring(i, 4);
            result.Append(Convert.ToInt32(section, 2).ToString("x"));
        }
        return result.ToString();
    }
}
