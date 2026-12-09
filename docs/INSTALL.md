# Installing OpsTools

`opstools` is packaged with standard Python `setuptools` (`requires-python >= 3.9`) and exposes two CLI entry points: `ops` and `opstools`. Its only runtime dependencies are `pydantic`, `jinja2`, and `pyyaml`.

Choose the setup that best matches how you plan to use it:

---

## Prerequisites

- **Python 3.9 or newer** (`python3 --version` on macOS/Linux, `py --version` on Windows)
- **`pip`** (included with standard Python 3.9+ installers)
- Optional (for global CLI installation): [`pipx`](https://pipx.pypa.io/) or [`uv`](https://docs.astral.sh/uv/)

---

## Option 1: Global CLI Install (Recommended for Everyday Use)

Using **`pipx`** or **`uv`** installs `ops` and `opstools` into an isolated environment and places them on your `PATH`, so you can run `ops serve -L ~/my_railroad` from any folder without activating a `.venv`.

### Using `pipx`

```bash
# Install from your local clone (editable so git pulls take effect immediately):
pipx install -e /path/to/opsTools

# Or install directly from GitHub without cloning:
pipx install git+https://github.com/railnerd/opsTools.git
```

To upgrade or uninstall later:

```bash
pipx upgrade opstools
pipx uninstall opstools
```

### Using `uv`

```bash
# Editable install from your local clone:
uv tool install -e /path/to/opsTools

# Or install directly from GitHub:
uv tool install git+https://github.com/railnerd/opsTools.git
```

> **PATH Tip**: If `ops` isn't found right after installing with `pipx`, run `pipx ensurepath` and open a new terminal window.

---

## Option 2: Local Virtual Environment (`.venv`) for Development & Testing

If you are editing templates, customizing code, or running the `pytest` suite, use a project-local virtual environment:

```bash
git clone https://github.com/railnerd/opsTools.git
cd opsTools
python3 -m venv .venv
```

Activate the environment and install in editable mode with dev dependencies (`pytest`):

- **macOS / Linux (`zsh` / `bash`)**:
  ```bash
  source .venv/bin/activate
  pip install -e ".[dev]"
  ```
- **Windows (PowerShell)**:
  ```powershell
  .venv\Scripts\Activate.ps1
  pip install -e ".[dev]"
  ```

Run the test suite to verify everything works:

```bash
pytest -v
```

---

## Option 3: Direct Install from GitHub (`pip`)

Anyone with Python 3.9+ can install directly from GitHub into an active environment without cloning the repository:

```bash
pip install git+https://github.com/railnerd/opsTools.git
```

---

## Quick Verification & First Layout

Once installed, verify the CLI and scaffold a sample railroad workspace:

```bash
# Verify CLI is on PATH
ops --help

# Create a sample Southern Pacific Coast Division workspace
ops init --sample ~/my_railroad

# Launch the local OpsTools web app & simulator
ops serve -L ~/my_railroad
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

### Output Directory Behavior

- When targeting a layout directory (`-L ~/my_railroad`), generated HTML paperwork saves into `~/my_railroad/output/`.
- If you run `ops` inside the `opsTools` source repository without `-L` or `--out-dir`, outputs safely default to `~/.opstools/output/` so the git working tree stays clean.
