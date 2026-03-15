using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Input;
using Microsoft.Win32;
using System.IO;
using System.Diagnostics;
using DuplicateFinder.Domain.Models;
using DuplicateFinder.Application.UseCases;
using DuplicateFinder.Application.Interfaces;
using DuplicateFinder.Infrastructure.Services;
using DuplicateFinder.Infrastructure.Hashing;

namespace DuplicateFinder.Presentation;

public partial class MainWindow : Window
{
    private readonly LocalFileSystemService _fileSystem;
    private readonly FileLoggerService _logger;
    private bool _isScanning = false;
    private CancellationTokenSource? _cts;
    private List<DuplicateGroup> _duplicates = new();
    private Dictionary<string, Dictionary<string, CheckBox>> _selectionMap = new();
    private readonly string _logFolderPath;

    public MainWindow()
    {
        InitializeComponent();
        
        _logFolderPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "logs");
        _fileSystem = new LocalFileSystemService();
        _logger = new FileLoggerService(_logFolderPath);
        
        LogPathTextBlock.Text = _logFolderPath;
        StatusTextBlock.Text = "Ready";
    }

    private void LogPath_Click(object sender, MouseButtonEventArgs e)
    {
        try {
            if (Directory.Exists(_logFolderPath))
                Process.Start(new ProcessStartInfo(_logFolderPath) { UseShellExecute = true });
        } catch (Exception ex) { MessageBox.Show($"Could not open logs folder: {ex.Message}"); }
    }

    private void AddFolder_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFolderDialog();
        if (dialog.ShowDialog() == true)
        {
            if (!PathListBox.Items.Contains(dialog.FolderName))
                PathListBox.Items.Add(dialog.FolderName);
        }
    }

    private void RemoveFolder_Click(object sender, RoutedEventArgs e)
    {
        if (PathListBox.SelectedItem != null)
            PathListBox.Items.Remove(PathListBox.SelectedItem);
    }

    private async void StartScan_Click(object sender, RoutedEventArgs e)
    {
        if (_isScanning)
        {
            _cts?.Cancel();
            StatusTextBlock.Text = "Stopping scan...";
            return;
        }

        await PerformScan();
    }

    private async Task PerformScan()
    {
        if (PathListBox.Items.Count == 0)
        {
            MessageBox.Show("Please add at least one folder.");
            return;
        }

        _isScanning = true;
        _cts = new CancellationTokenSource();
        
        ScanButton.Content = "Stop Scan";
        ScanButton.Background = new SolidColorBrush(Color.FromRgb(209, 52, 56)); 
        
        ResultPanel.Children.Clear();
        _selectionMap.Clear();

        var roots = PathListBox.Items.Cast<string>().ToList();
        var strategy = SimilarDetectionCheckBox.IsChecked == true 
            ? (IHashingStrategy)new PHashHashingStrategy() 
            : new MD5HashingStrategy();
        
        var useCase = new ScanMediaUseCase(_fileSystem, strategy, _logger);
        
        var progress = new Progress<ScanProgress>(p => {
            StatusTextBlock.Text = p.Status;
            ScanProgressBar.Value = p.Percentage * 100;
        });

        try
        {
            _duplicates = await useCase.ExecuteAsync(roots, progress, _cts.Token);
            DisplayResults();
            StatusTextBlock.Text = $"Found {_duplicates.Count} duplicate sets.";
            await SaveScanLog();
        }
        catch (OperationCanceledException)
        {
            StatusTextBlock.Text = "Scan cancelled.";
            _duplicates.Clear();
            ResultPanel.Children.Clear();
        }
        catch (Exception ex)
        {
            MessageBox.Show($"Error: {ex.Message}");
        }
        finally
        {
            _isScanning = false;
            _cts?.Dispose();
            _cts = null;
            ScanButton.Content = "Start Scan";
            ScanButton.Background = new SolidColorBrush(Color.FromRgb(0, 122, 204));
        }
    }

    private void DisplayResults()
    {
        foreach (var group in _duplicates)
        {
            var groupContainer = new StackPanel { Margin = new Thickness(0, 0, 0, 20) };
            groupContainer.Children.Add(new TextBlock { 
                Text = $"Hash: {group.HashValue.Substring(0, Math.Min(12, group.HashValue.Length))}...", 
                FontWeight = FontWeights.Bold, Foreground = Brushes.White, Margin = new Thickness(0, 0, 0, 10)
            });

            _selectionMap[group.HashValue] = new Dictionary<string, CheckBox>();

            for (int i = 0; i < group.Files.Count; i++)
            {
                var file = group.Files[i];
                var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(10, 5, 0, 5) };
                
                var cb = new CheckBox { IsChecked = (i == 0), VerticalAlignment = VerticalAlignment.Center };
                _selectionMap[group.HashValue][file.FullPath] = cb;
                
                var pathBtn = new Button { 
                    Content = file.FullPath, Background = Brushes.Transparent, BorderThickness = new Thickness(0),
                    Foreground = Brushes.SkyBlue, Cursor = Cursors.Hand,
                    Margin = new Thickness(10, 0, 0, 0)
                };
                pathBtn.Click += (s, ev) => _fileSystem.OpenFile(file.FullPath);

                row.Children.Add(cb);
                row.Children.Add(pathBtn);
                groupContainer.Children.Add(row);
            }
            ResultPanel.Children.Add(groupContainer);
        }
    }

    private async Task SaveScanLog()
    {
        var sb = new StringBuilder();
        sb.AppendLine($"[SCAN SUMMARY] {DateTime.Now}");
        sb.AppendLine($"Mode: {(SimilarDetectionCheckBox.IsChecked == true ? "Similar" : "Exact")}");
        sb.AppendLine($"Groups: {_duplicates.Count}");
        foreach (var g in _duplicates)
        {
            sb.AppendLine($"Hash: {g.HashValue}");
            foreach (var f in g.Files)
            {
                bool isChecked = _selectionMap.ContainsKey(g.HashValue) && 
                                 _selectionMap[g.HashValue].ContainsKey(f.FullPath) && 
                                 _selectionMap[g.HashValue][f.FullPath].IsChecked == true;
                string label = isChecked ? "[KEEP]" : "[DUP]";
                sb.AppendLine($"  {label} {f.FullPath}");
            }
        }
        await _logger.LogAsync("scan", sb.ToString());
    }

    private async void MoveDuplicates_Click(object sender, RoutedEventArgs e)
    {
        if (_duplicates.Count == 0) return;
        var dialog = new OpenFolderDialog { Title = "Select Target Folder" };
        if (dialog.ShowDialog() == true)
        {
            var targetRoot = dialog.FolderName;
            var organizeUseCase = new OrganizeMediaUseCase(_fileSystem, _logger);
            var groupsToMove = GetUncheckedGroups();
            if (!groupsToMove.Any()) return;

            try {
                var movedFiles = organizeUseCase.MoveFiles(groupsToMove, targetRoot);
                MessageBox.Show($"Successfully moved {movedFiles.Count} files.");
                
                ResultPanel.Children.Clear();
                _duplicates.Clear();
                StatusTextBlock.Text = $"Organize complete. {movedFiles.Count} files moved.";
                
                await LogOrganizeResult("move", movedFiles.Select(m => $"FROM: {m.Source} -> TO: {m.Destination}"));
            } catch (Exception ex) { MessageBox.Show($"Error: {ex.Message}"); }
        }
    }

    private async void DeleteDuplicates_Click(object sender, RoutedEventArgs e)
    {
        if (_duplicates.Count == 0) return;
        var groupsToDelete = GetUncheckedGroups();
        int count = groupsToDelete.Sum(g => g.Files.Count - 1);
        if (MessageBox.Show($"Delete {count} files permanently?", "Confirm", MessageBoxButton.YesNo) == MessageBoxResult.Yes)
        {
            var organizeUseCase = new OrganizeMediaUseCase(_fileSystem, _logger);
            try {
                var deletedFiles = organizeUseCase.DeleteFiles(groupsToDelete);
                MessageBox.Show($"Successfully deleted {deletedFiles.Count} files.");
                
                ResultPanel.Children.Clear();
                _duplicates.Clear();
                StatusTextBlock.Text = $"Cleanup complete. {deletedFiles.Count} files deleted.";
                
                await LogOrganizeResult("delete", deletedFiles.Select(d => $"DELETED: {d}"));
            } catch (Exception ex) { MessageBox.Show($"Error: {ex.Message}"); }
        }
    }

    private async Task LogOrganizeResult(string op, IEnumerable<string> details)
    {
        var sb = new StringBuilder();
        sb.AppendLine($"[OPERATION: {op.ToUpper()}] {DateTime.Now}");
        foreach (var detail in details) sb.AppendLine(detail);
        await _logger.LogAsync(op, sb.ToString());
    }

    private List<DuplicateGroup> GetUncheckedGroups()
    {
        var result = new List<DuplicateGroup>();
        foreach (var g in _duplicates)
        {
            var uncheckedFiles = g.Files.Where(f => _selectionMap[g.HashValue][f.FullPath].IsChecked != true).ToList();
            if (uncheckedFiles.Any())
            {
                var tempGroup = new DuplicateGroup(g.HashValue);
                tempGroup.Files.Add(new MediaFile("DUMMY", "DUMMY")); 
                tempGroup.Files.AddRange(uncheckedFiles);
                result.Add(tempGroup);
            }
        }
        return result;
    }
}
