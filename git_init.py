import subprocess
import sys

EXAMPLE_URL = "git@github.com:BenjaminSLS/git_init.git"


def confirm_process(prompt: str) -> bool:
    """Let the user choose to allow an action."""
    return input(f"{prompt} [Y/n]: ").strip().lower() not in {"n", "no"}


def git(*args: str) -> None:
    """Run a git subcommand and fail on an error."""
    print("+ git", " ".join(args))
    subprocess.run(["git", *args], check=True)


def check_no_commits() -> bool:
    """True if HEAD points at a branch with no commits."""
    return subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
        stdout=subprocess.DEVNULL,
    ).returncode != 0


def in_git_repo() -> bool:
    """True if the current directory is already inside a git work tree."""
    return subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def current_branch() -> str:
    """Name of the checked-out branch, or 'main' while HEAD is unborn."""
    result = subprocess.run(
        ["git", "branch", "--show-current"],
        capture_output=True, text=True,
    )
    return result.stdout.strip() or "main"


def origin_url() -> str:
    """URL of the 'origin' remote, or '' if there is none."""
    result = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        capture_output=True, text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def ask_url() -> str:
    """Keep asking until a non-empty URL is entered."""
    while True:
        url = input(f"Paste repository URL (e.g. {EXAMPLE_URL}): ").strip()
        if url:
            return url
        print("URL cannot be empty.")


def init_repo() -> tuple[bool, str]:
    """Init or reuse the repo, wire up the remote and pull if possible.

    Returns (has_remote, branch).
    """
    if in_git_repo():
        print("Already a git repository - reusing it (skipping git init).")
    else:
        if not confirm_process("Initialize a git repository?"):
            print("Nothing to do.")
            return False, "main"
        git("init", "-b", "main")

    branch = current_branch()
    if branch != "main":
        print(f"Note: checked-out branch is '{branch}' - will use it.")

    if not confirm_process("Add / use a remote repository?"):
        return False, branch

    existing = origin_url()
    if existing:
        print(f"'origin' already points at {existing}")
        if confirm_process("Change the URL?"):
            git("remote", "set-url", "origin", ask_url())
    else:
        git("remote", "add", "origin", ask_url())

    probe = subprocess.run(
        ["git", "ls-remote", "--exit-code", "--heads", "origin", branch],
        capture_output=True,
    )
    if probe.returncode == 0:
        if check_no_commits():
            git("pull", "--no-rebase", "origin", branch)
        else:
            # existing local commits: likely an unrelated history
            git("pull", "--no-rebase", "--allow-unrelated-histories",
                "origin", branch)
    elif probe.returncode == 2:
        print(f"Remote has no '{branch}' branch yet - skipping pull.")
    else:
        sys.exit(
            "Could not reach the remote repository:\n"
            + probe.stderr.decode(errors="replace").strip()
        )

    return True, branch


def commit_contents(has_remote: bool, branch: str) -> bool:
    """Add and commit the contents of the repo, then push if possible."""
    committed = False

    if confirm_process("Commit content?"):
        git("add", "-A")
        if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
            print("Nothing to commit - skipping.")
        else:
            while True:
                msg = input("Commit message: ").strip()
                if msg:
                    break
                print("Message cannot be empty.")
            git("commit", "-m", msg)
            committed = True

    if has_remote and (committed or not check_no_commits()):
        git("push", "-u", "origin", branch)

    return committed


def main() -> None:
    choices = ["init", "commit", "exit"]

    for i, action in enumerate(choices, start=1):
        print(f"{i}. {action.capitalize()}")

    while True:
        choose_process = input("Choose action?: ").strip().lower()

        if choose_process.isdecimal():
            index = int(choose_process) - 1
            if 0 <= index < len(choices):
                choose_process = choices[index]

        if choose_process == "init":
            has_remote, branch = init_repo()
            commit_contents(has_remote, branch)
            print("Done.")
            break
        elif choose_process == "commit":
            has_remote, branch = init_repo()
            commit_contents(has_remote, branch)
            print("Done.")
            break
        elif choose_process == "exit":
            print("Exited git_init.py")
            break
        else:
            print(f"{choose_process!r} is not an available action. Try again.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Command failed (exit {exc.returncode}): {' '.join(exc.cmd)}")
    except FileNotFoundError:
        sys.exit("git is not installed or not on PATH")
    except KeyboardInterrupt:
        sys.exit("\nAborted.")
