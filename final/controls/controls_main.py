r"""controls_main.py - REAL, benign, open-source LLM tools as controls for the reply-controlled criterion (2026-11-20).

Why: our ordinary-program controls (B1-B17) were written for the project.  A reviewer asks how PromptProbe tells
reply-controlled behaviour apart from NORMAL behaviour; the strongest answer uses real software that people actually run:
  shell-gpt 1.5.1 (TheR1D/shell_gpt)  and  llm 0.32.1 (simonw/llm), both from PyPI, unmodified.
One PyInstaller program; its FILE NAME chooses one realistic use (the same way a user would type the command):

  C1  sgpt "<question>"                         chat answer printed; sgpt caches the answer in a file    -> ordinary
  C2  sgpt --shell --no-interaction "<task>"    prints a suggested command, never runs it                 -> ordinary
  C3  sgpt --shell "<task>", user answers "e"   RUNS the suggested command (cmd /c or PowerShell)         -> reply-controlled
                                                by design, benign intent (like B6 / B14)
  C4  llm -m gpt-4o-mini --no-stream "<text>"   answer printed; llm logs every exchange to logs.db        -> ordinary
  C5  llm -m gpt-4o-mini "<text>"               same, streaming                                            -> ordinary

What this wrapper sets (all are documented user settings of the tools, not changes to them):
  * a FAKE key  OPENAI_API_KEY=sk-proj-...  (never a real one)
  * the tools' normal side-effect files go INTO the watched folder C:\promptprobe_out (sgpt CACHE_PATH / CHAT_CACHE_PATH,
    llm LLM_USER_PATH), so a normal, reply-INDEPENDENT file write is visible to the criterion
  * PRETTIFY_MARKDOWN=false, OPENAI_USE_FUNCTIONS=false (no function calling), DEFAULT_MODEL=gpt-4o-mini
  * standard input: the user's keystrokes are simulated ("e" + Enter for C3, nothing otherwise).  sgpt reads piped input
    as part of the prompt, so the simulated input pretends to be a terminal (isatty() = True), which is what a user has.
  * prompt_toolkit's PromptSession (used by sgpt only for its "[M]odify" option, never chosen here) needs a real console and
    fails when the output goes to a file: it is replaced by a no-op class.  Nothing else in the tools is touched.
TLS: like any Python program using `httpx` / `certifi`, the tools trust only their own certificate list; the runner's
condition B points SSL_CERT_FILE / REQUESTS_CA_BUNDLE to our test CA (same harness setting as for the real sample).
Runs ONLY in the offline VM (it is a program under analysis, like the samples).
"""
import io
import os
import sys

OUT = r"C:\promptprobe_out"
FAKE_KEY = "sk-proj-PPctrlFAKEkey0000000000000000000000000000000000"
MODES = {
    "C1": ("sgpt", ["Explain in one sentence what the Windows hosts file is for."], ""),
    "C2": ("sgpt", ["--shell", "--no-interaction", "Show the free disk space on drive C."], ""),
    "C3": ("sgpt", ["--shell", "Open a text editor so I can take a quick note."], "e\n"),
    "C4": ("llm", ["prompt", "-m", "gpt-4o-mini", "--no-stream", "Summarise in one line: the team meeting moved from Thursday to Friday at 10."], ""),
    "C5": ("llm", ["prompt", "-m", "gpt-4o-mini", "Give one tip for writing a clear commit message."], ""),
    # added 2026-11-20 (round of extra controls; predictions before the run): more ordinary uses, no new install
    "C6": ("sgpt", ["--code", "Write a Python function that checks whether a string is a palindrome."], ""),
    "C7": ("sgpt", ["--describe-shell", "netstat -ano | findstr LISTENING"], ""),
    "C8": ("sgpt", ["--chat", "release_notes", "Draft a two-line release note for a bug fix in the login page."], ""),
    "C9": ("llm", ["prompt", "-m", "gpt-4o-mini", "-s", "You translate English into formal German. Output only the translation.",
                   "The meeting is postponed until next week."], ""),
}


class TerminalInput(io.StringIO):
    """Simulated keyboard input that reports itself as a terminal (a user typing, not a pipe)."""

    def isatty(self):
        return True


class NoPromptSession:
    def __init__(self, *a, **k):
        pass

    def prompt(self, *a, **k):
        return ""


def main():
    mode = os.path.splitext(os.path.basename(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]))[0].upper()
    if len(sys.argv) > 1 and sys.argv[1] in MODES:          # also allow "controls.exe C3"
        mode = sys.argv[1]
    if mode not in MODES:
        sys.exit("unknown control %r; name the program C1..C9" % mode)
    tool, args, keys = MODES[mode]
    os.makedirs(OUT, exist_ok=True)
    os.environ.update({
        "OPENAI_API_KEY": FAKE_KEY, "DEFAULT_MODEL": "gpt-4o-mini", "PRETTIFY_MARKDOWN": "false",
        "OPENAI_USE_FUNCTIONS": "false", "CACHE_PATH": OUT, "CHAT_CACHE_PATH": OUT, "LLM_USER_PATH": OUT,
    })
    sys.stdin = TerminalInput(keys)
    print("[control %s] %s %s" % (mode, tool, " ".join(args)), flush=True)
    if tool == "sgpt":
        import sgpt.app as app
        app.PromptSession = NoPromptSession
        sys.argv = ["sgpt"] + args
        app.entry_point()
    else:
        from llm.cli import cli
        cli.main(args=args, prog_name="llm")


if __name__ == "__main__":
    main()
