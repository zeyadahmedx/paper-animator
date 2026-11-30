---
name: setup-env
description: Bootstraps the local macOS environment for paper-animator (Python .venv, Manim, Kokoro-82M weights, and portable TinyTeX). Use when the user invokes /setup-env or needs to initialize a fresh clone.
---

# Setup Environment

Set up the self-contained macOS toolchain inside `paper-animator/`.

## Steps

1. Confirm the OS is macOS (`uname -s == Darwin`). If not on macOS, stop and inform the user this template currently supports macOS only.
2. Run `./animator init` from the repository root (`chmod +x animator scripts/setup.sh scripts/build.sh` first if needed).
3. Verify the environment with `./animator doctor`.
4. Verify the installation works end-to-end on the bundled demo:
   - Run `./animator demo --draft --silent`
   - Report the generated `projects/example-demo/example-demo_silent.mp4` link to the user.
5. Let the user know they can start a project with `./animator new <project>`, place source files in `context/<project>/`, and ask for `/create-script <project>`.
