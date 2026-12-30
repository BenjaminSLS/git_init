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


def init_repo() -> None:
    """Prompt the user through init."""
    if not confirm_process("Initialize a git repository?"):
        print("Nothing to do.")
        return

    git("init", "-b", "main")

    has_remote = confirm_process("Add a remote repository?")

    if has_remote:
        while True:
            url = input(f"Paste repository URL (e.g. {EXAMPLE_URL}): ").strip()
            if url:
                break
            print("URL cannot be empty.")

        git("remote", "add", "origin", url)

        probe = subprocess.run(
            ["git", "ls-remote", "--exit-code", "--heads", "origin", "main"],
            capture_output=True,
        )
        if probe.returncode == 0:
            git("pull", "--no-rebase", "origin", "main")
        elif probe.returncode == 2:
            print("Remote has no 'main' branch yet - skipping pull.")
        else:
            sys.exit(
                "Could not reach the remote repository:\n"
                + probe.stderr.decode(errors="replace").strip()
            )


def commit_contents() -> None:
    """Add and commit the contents of the repo."""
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
        git("push", "-u", "origin", "main")


def main() -> None:
    choices = ["init", "commit", "exit"]

    for i, action in enumerate(choices, start=1):
        print(f"{i}. {action.capitalize()}")

    while True:
        choose_process = input("Choose action?: ").strip().lower()

        if choose_process.isdecimal():
            index = int(choose_process) - 1

            if 0 <= index <= len(choices):
                choose_process = choices[index]

        if choose_process == "init":
            init_repo()
            commit_contents()
            print("Initialized git repository")
            break
        elif choose_process == "commit":
            commit_contents()
            print("Commited to git repository")
            break
        elif choose_process == "exit":
            print("Exited git_init.py")
            break
        else:
            print(f"{commit_contents()} is not an available action. Try again.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Command failed (exit {exc.returncode}): {' '.join(exc.cmd)}")
    except FileNotFoundError:
        sys.exit("git is not installed or not on PATH")
    except KeyboardInterrupt:
        sys.exit("\nAborted.")
