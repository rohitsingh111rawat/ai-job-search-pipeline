"""Show the short run update as a desktop pop-up.

  python tools/notify.py                    shows the first line of work/updates/latest.md
  python tools/notify.py "Setup" "Done."    shows your own text

Windows, macOS and Linux (with notify-send) are supported. Anywhere else, or if the pop-up
cannot be shown, the message is printed instead and the run carries on. It never fails a run.
"""
import os, shutil, subprocess, sys

WINDOWS = r"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$esc = { param($s) [System.Security.SecurityElement]::Escape($s) }
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml("<toast><visual><binding template=`"ToastGeneric`"><text>$(& $esc $env:NOTIFY_TITLE)</text><text>$(& $esc $env:NOTIFY_MESSAGE)</text></binding></visual></toast>")
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
"""
MAC = 'on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run'


def command(title, message, platform=sys.platform):
    """The command to run for this system, or None when no pop-up tool is available.
    The text is passed as data (arguments or environment), never pasted into a script."""
    if platform.startswith("win"):
        return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", WINDOWS]
    if platform == "darwin" and shutil.which("osascript"):
        return ["osascript", "-e", MAC, title, message]
    if shutil.which("notify-send"):
        return ["notify-send", "--", title, message]
    return None


def notify(title, message):
    cmd = command(title, message)
    if cmd:
        env = dict(os.environ, NOTIFY_TITLE=title, NOTIFY_MESSAGE=message)
        try:
            subprocess.run(cmd, env=env, check=True, timeout=20, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "pop-up shown"
        except (OSError, subprocess.SubprocessError):
            pass
    print(f"{title}: {message}")
    return "no pop-up on this system; printed instead"


def from_file():
    """The run's update: the first line of work/updates/latest.md. Reading it from a file
    means no text from a job posting or email is ever pasted into a shell command."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "updates", "latest.md")
    try:
        with open(path, encoding="utf-8-sig") as f:
            return next((line.strip(" #\n") for line in f if line.strip()), "")
    except OSError:
        return ""


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 1:
        message = from_file() or "Run finished. No update file was written."
    elif len(sys.argv) == 3:
        message = sys.argv[1] + ": " + sys.argv[2]
    else:
        sys.exit('Usage: python tools/notify.py            (shows the first line of work/updates/latest.md)\n'
                 '       python tools/notify.py "<title>" "<message>"')
    # The title is fixed, so no outside text can ever be read as an option by the pop-up tool.
    print(notify("Job pipeline", message[:300]))
