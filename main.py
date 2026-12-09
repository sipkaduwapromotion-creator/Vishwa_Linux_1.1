from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import webbrowser
import zipfile
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


APP_TITLE = "Debian ISO Customizer"


def safe_name(value: str) -> str:
    value = "".join(c if c.isalnum() or c in "-_" else "-" for c in value.strip())
    return value.strip("-") or "custom-linux"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("760x620")
        self.minsize(680, 560)
        self.base_iso = tk.StringVar()
        self.logo = tk.StringVar()
        self.wallpaper = tk.StringVar()
        self.icons = tk.StringVar()
        self.theme = tk.StringVar()
        self.os_name = tk.StringVar(value="Vishwa Linux")
        self.version = tk.StringVar(value="1.0")
        self.username = tk.StringVar(value="user")
        self.base_url = tk.StringVar()
        self.repo = tk.StringVar()
        self.desktop = tk.StringVar(value="xfce")
        self.output = tk.StringVar()
        self._build_ui()

    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        ttk.Label(self, text=APP_TITLE, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=22, pady=(18, 2))
        ttk.Label(self, text="Create a branded Debian live-build project and run it with GitHub Actions.").pack(anchor="w", padx=22, pady=(0, 15))

        outer = ttk.Frame(self, padding=20)
        outer.pack(fill="both", expand=True)
        self._section(outer, "Project settings", 0)
        fields = [("OS name", self.os_name), ("Version", self.version), ("Default username", self.username), ("Desktop", self.desktop)]
        for row, (label, var) in enumerate(fields, 1):
            ttk.Label(outer, text=label, width=20).grid(row=row, column=0, sticky="w", pady=5)
            if label == "Desktop":
                ttk.Combobox(outer, textvariable=var, values=["xfce", "lxqt", "mate", "cinnamon", "gnome"], state="readonly", width=35).grid(row=row, column=1, sticky="ew", pady=5)
            else:
                ttk.Entry(outer, textvariable=var, width=48).grid(row=row, column=1, sticky="ew", pady=5)

        self._section(outer, "Branding files", 5)
        for row, label, var in [(6, "Base Debian ISO (optional)", self.base_iso), (7, "Logo / boot image", self.logo), (8, "Wallpaper", self.wallpaper), (9, "Icon theme folder/ZIP", self.icons), (10, "GTK theme folder/ZIP", self.theme)]:
            ttk.Label(outer, text=label, width=20).grid(row=row, column=0, sticky="w", pady=5)
            ttk.Entry(outer, textvariable=var).grid(row=row, column=1, sticky="ew", pady=5)
            ttk.Button(outer, text="Browse", command=lambda v=var: self._browse(v)).grid(row=row, column=2, padx=(8, 0), pady=5)

        self._section(outer, "GitHub build", 11)
        ttk.Label(outer, text="Base ISO direct URL", width=20).grid(row=12, column=0, sticky="w", pady=5)
        ttk.Entry(outer, textvariable=self.base_url).grid(row=12, column=1, columnspan=2, sticky="ew", pady=5)
        ttk.Label(outer, text="GitHub repo (owner/name)", width=20).grid(row=13, column=0, sticky="w", pady=5)
        ttk.Entry(outer, textvariable=self.repo).grid(row=13, column=1, columnspan=2, sticky="ew", pady=5)
        outer.columnconfigure(1, weight=1)

        buttons = ttk.Frame(self, padding=(20, 0, 20, 15)); buttons.pack(fill="x")
        ttk.Button(buttons, text="Generate Project ZIP", command=self.generate).pack(side="left")
        ttk.Button(buttons, text="Open GitHub Actions", command=self.open_actions).pack(side="left", padx=8)
        ttk.Button(buttons, text="Exit", command=self.destroy).pack(side="right")
        self.status = ttk.Label(self, text="Ready", relief="sunken", anchor="w")
        self.status.pack(fill="x", side="bottom")

    def _section(self, parent, text, row):
        ttk.Separator(parent).grid(row=row, column=0, columnspan=3, sticky="ew", pady=(12, 5))
        ttk.Label(parent, text=text, font=("Segoe UI", 10, "bold")).grid(row=row, column=0, columnspan=3, sticky="w")

    def _browse(self, var):
        path = filedialog.askopenfilename() if var in [self.base_iso, self.logo, self.wallpaper] else filedialog.askopenfilename()
        if path: var.set(path)

    def _write_project(self, root: Path):
        (root / ".github/workflows").mkdir(parents=True)
        (root / "config").mkdir()
        config = {"os_name": self.os_name.get(), "version": self.version.get(), "username": self.username.get(), "desktop": self.desktop.get(), "base_iso_url": self.base_url.get(), "github_repo": self.repo.get()}
        (root / "config/settings.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
        assets = {"logo": self.logo.get(), "wallpaper": self.wallpaper.get(), "icons": self.icons.get(), "theme": self.theme.get()}
        for key, source in assets.items():
            if source and os.path.exists(source):
                target = root / "assets" / key
                target.parent.mkdir(exist_ok=True)
                if os.path.isdir(source): shutil.copytree(source, target, dirs_exist_ok=True)
                else: shutil.copy2(source, target.with_suffix(Path(source).suffix))
        (root / "build.sh").write_text(BUILD_SH, encoding="utf-8")
        workflow = WORKFLOW.replace("__BASE_URL__", self.base_url.get())
        (root / ".github/workflows/build-iso.yml").write_text(workflow, encoding="utf-8")
        (root / "README.md").write_text("Generated Debian live-build project. Edit config/settings.json and run the GitHub Actions workflow.", encoding="utf-8")

    def generate(self):
        dest = filedialog.asksaveasfilename(defaultextension=".zip", filetypes=[("ZIP archive", "*.zip")], initialfile=f"{safe_name(self.os_name.get())}-build.zip")
        if not dest: return
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "debian-iso-project"; root.mkdir()
            self._write_project(root)
            with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
                for p in root.rglob("*"):
                    if p.is_file(): z.write(p, p.relative_to(root.parent))
        self.output.set(dest); self.status.config(text=f"Created: {dest}")
        messagebox.showinfo(APP_TITLE, "Project ZIP created successfully. Upload its contents to a GitHub repository, then run Actions.")

    def open_actions(self):
        repo = self.repo.get().strip()
        if not repo or "/" not in repo:
            messagebox.showwarning(APP_TITLE, "Enter GitHub repo as owner/name first."); return
        webbrowser.open(f"https://github.com/{repo}/actions")


BUILD_SH = r'''#!/usr/bin/env bash
set -euo pipefail
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y live-build debootstrap xorriso isolinux squashfs-tools rsync curl unzip
source config/settings.env
lb clean --purge || true
lb config --distribution bookworm --archive-areas "main contrib non-free-firmware" --debian-installer live --binary-images iso-hybrid --bootappend-live "boot=live username=${DEFAULT_USER} hostname=${OS_SLUG}"
mkdir -p config/package-lists config/includes.chroot/usr/share/backgrounds config/includes.chroot/usr/share/icons config/includes.chroot/usr/share/themes config/includes.chroot/etc
echo "${DESKTOP_PACKAGE}" > config/package-lists/desktop.list.chroot
echo "${OS_NAME} ${OS_VERSION}" > config/includes.chroot/etc/os-release.custom
if [ -f assets/wallpaper* ]; then cp assets/wallpaper* config/includes.chroot/usr/share/backgrounds/custom-wallpaper; fi
if [ -d assets/icons ]; then cp -a assets/icons/. config/includes.chroot/usr/share/icons/; fi
if [ -d assets/theme ]; then cp -a assets/theme/. config/includes.chroot/usr/share/themes/; fi
lb build
'''

WORKFLOW = r'''name: Build Debian ISO
on: {workflow_dispatch: {}}
jobs:
  build:
    runs-on: ubuntu-24.04
    permissions: {contents: read}
    steps:
      - uses: actions/checkout@v4
      - name: Download base ISO if configured
        env:
          BASE_ISO_URL: "__BASE_URL__"
        run: |
          if [ -n "$BASE_ISO_URL" ]; then curl -L --fail --retry 3 "$BASE_ISO_URL" -o base.iso; fi
      - name: Prepare settings
        run: |
          python3 - <<'PY'
          import json, os, re
          c=json.load(open('config/settings.json'))
          slug=re.sub(r'[^a-z0-9-]+','-',c['os_name'].lower()).strip('-') or 'custom-linux'
          desktop={'xfce':'task-xfce-desktop','lxqt':'task-lxqt-desktop','mate':'task-mate-desktop','cinnamon':'task-cinnamon-desktop','gnome':'task-gnome-desktop'}.get(c['desktop'],'task-xfce-desktop')
          open('config/settings.env','w').write(f"OS_NAME='{c['os_name']}'\nOS_VERSION='{c['version']}'\nDEFAULT_USER='{c['username']}'\nOS_SLUG='{slug}'\nDESKTOP_PACKAGE='{desktop}'\n")
          PY
      - name: Build ISO with Debian live-build
        run: sudo bash build.sh
      - uses: actions/upload-artifact@v4
        with: {name: custom-debian-iso, path: "*.iso", if-no-files-found: error}
'''


if __name__ == "__main__":
    App().mainloop()
