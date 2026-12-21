import os
from pathlib import Path
import shutil
import subprocess


INFRASTRUCTURE_DIRECTORY = Path(__file__).resolve().parent.parent
FRONTEND_DIRECTORY = INFRASTRUCTURE_DIRECTORY.parent / "frontend"
BUILD_DIRECTORY = INFRASTRUCTURE_DIRECTORY / ".build"
TEMPORARY_PROJECT = BUILD_DIRECTORY / "frontend-project"
DEPLOYMENT_ASSETS = BUILD_DIRECTORY / "frontend-assets"
IGNORED_DIRECTORIES = {"node_modules", ".angular", ".git", ".vscode", "dist"}


def _ignore(directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in IGNORED_DIRECTORIES}


def _link_node_modules() -> None:
    source = FRONTEND_DIRECTORY / "node_modules"
    destination = TEMPORARY_PROJECT / "node_modules"
    if not source.is_dir():
        raise FileNotFoundError(
            f"Frontend dependencies are missing at {source}; run npm ci in frontend."
        )

    if os.name == "nt":
        subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(destination), str(source)],
            check=True,
            capture_output=True,
            text=True,
        )
    else:
        destination.symlink_to(source, target_is_directory=True)


def main() -> None:
    shutil.rmtree(TEMPORARY_PROJECT, ignore_errors=True)
    shutil.rmtree(DEPLOYMENT_ASSETS, ignore_errors=True)
    BUILD_DIRECTORY.mkdir(parents=True, exist_ok=True)

    shutil.copytree(FRONTEND_DIRECTORY, TEMPORARY_PROJECT, ignore=_ignore)
    try:
        _link_node_modules()
        environment_file = TEMPORARY_PROJECT / "src" / "environments" / "environment.ts"
        environment_file.write_text(
            "export const environment = { production: true, apiUrl: '' };\n",
            encoding="utf-8",
        )

        node = shutil.which("node")
        if node is None:
            raise FileNotFoundError("Node.js is required to build the Angular frontend.")
        angular_cli = FRONTEND_DIRECTORY / "node_modules" / "@angular" / "cli" / "bin" / "ng.js"
        output_path = os.path.relpath(DEPLOYMENT_ASSETS, TEMPORARY_PROJECT)
        subprocess.run(
            [
                node,
                str(angular_cli),
                "build",
                "--configuration",
                "production",
                "--output-path",
                output_path,
            ],
            cwd=TEMPORARY_PROJECT,
            check=True,
        )
    finally:
        shutil.rmtree(TEMPORARY_PROJECT, ignore_errors=True)


if __name__ == "__main__":
    main()
