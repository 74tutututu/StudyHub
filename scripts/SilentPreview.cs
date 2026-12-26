using System;
using System.Diagnostics;
using System.IO;

// A GUI-subsystem entry point prevents a console at task startup.
internal static class SilentPreview
{
    private static int Main(string[] args)
    {
        try
        {
            if (args.Length != 1 && args.Length != 2) return 2;
            string scripts = Directory.GetParent(AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\')).FullName;
            string runner = Path.Combine(scripts, "run_scheduled_deploy.ps1");
            string scheduler = args[0];
            if (!scheduler.StartsWith("/") || !scheduler.EndsWith("/scheduled_deploy.py", StringComparison.Ordinal)
                || scheduler.IndexOfAny(new[] { '"', '\r', '\n' }) >= 0) return 2;
            string arguments = "-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned"
                + " -File \"" + runner + "\" -SchedulerPath \"" + scheduler + "\"";
            if (args.Length == 2)
            {
                if (!Path.IsPathRooted(args[1]) || args[1].Contains("\"")
                    || !String.Equals(Path.GetFileName(args[1]), "git.exe", StringComparison.OrdinalIgnoreCase))
                    return 2;
                arguments += " -GitPath \"" + args[1] + "\"";
            }

            var start = new ProcessStartInfo {
                FileName = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"),
                Arguments = arguments,
                UseShellExecute = false,
                CreateNoWindow = true
            };
            using (var child = Process.Start(start))
            {
                child.WaitForExit();
                return child.ExitCode;
            }
        }
        catch (Exception)
        {
            return 1;
        }
    }
}
