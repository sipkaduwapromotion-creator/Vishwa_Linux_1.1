# Debian ISO Customizer for Windows

Windows GUI tool for preparing a branded Debian-based live ISO build and starting a GitHub Actions build.

## Features

- Select a Debian ISO as the base image
- Set OS name, version, username and desktop package set
- Add logo, wallpaper, icon theme and GTK theme files
- Generate a GitHub Actions workflow using Debian live-build
- Package the customization project as a ZIP
- Open the GitHub Actions page after pushing the generated project

## Important

GitHub Actions cannot upload a large base ISO reliably as a normal repository file. The generated workflow supports either:

1. A public HTTPS URL in `BASE_ISO_URL`, or
2. A small/private repository asset downloaded with a GitHub token.

For the easiest setup, upload the base Debian ISO to a release/private object store and put its direct URL in the app.

## Run from source

```powershell
py -m pip install -r requirements.txt
py main.py
```

## Build Windows EXE

```powershell
pyinstaller --noconfirm --onefile --windowed --name DebianISOBuilder main.py
```

The GitHub workflow `.github/workflows/build-windows-exe.yml` builds the EXE automatically.
