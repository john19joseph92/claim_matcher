from pathlib import Path
import shutil
import subprocess


INFRASTRUCTURE_DIRECTORY = Path(__file__).resolve().parent.parent
FRONTEND_SOURCE = INFRASTRUCTURE_DIRECTORY.parent / "frontend" / "src"
LINT_SOURCE = INFRASTRUCTURE_DIRECTORY / ".build" / "frontend-lint"
ESLINT_CLI = INFRASTRUCTURE_DIRECTORY / "node_modules" / "eslint" / "bin" / "eslint.js"


def main() -> None:
    node = shutil.which("node")
    if node is None:
        raise FileNotFoundError("Node.js is required to lint frontend TypeScript.")
    if not ESLINT_CLI.is_file():
        raise FileNotFoundError(
            f"ESLint is missing at {ESLINT_CLI}; run npm install in infrastructure."
        )

    shutil.rmtree(LINT_SOURCE, ignore_errors=True)
    shutil.copytree(FRONTEND_SOURCE, LINT_SOURCE)
    try:
        subprocess.run(
            [node, str(ESLINT_CLI), str(LINT_SOURCE), "--ext", ".ts"],
            cwd=INFRASTRUCTURE_DIRECTORY,
            check=True,
        )
    finally:
        shutil.rmtree(LINT_SOURCE, ignore_errors=True)


if __name__ == "__main__":
    main()
