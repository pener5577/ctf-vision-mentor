"""Build Windows x64 artifacts from a fresh staging area, without installing anything."""

import argparse
import hashlib
from importlib.metadata import distribution
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = "CTFVisionMentor"


def compiler(path):
    if path:
        candidates = [path, shutil.which(path)]
    else:
        candidates = [shutil.which("ISCC.exe")] + [
            Path(os.environ[key]) / "Inno Setup 6" / "ISCC.exe"
            for key in ("ProgramFiles(x86)", "ProgramFiles") if key in os.environ]
        if "LOCALAPPDATA" in os.environ:
            candidates.append(Path(os.environ["LOCALAPPDATA"]) / "Programs/Inno Setup 6/ISCC.exe")
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate).resolve()
    raise SystemExit("Inno Setup 6.7.4+ not found. Specify -IsccPath with the ISCC.exe path.")


def add(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)


def stage_data(bundle, iscc):
    # Only stage known application assets. Never copy a checkout, a whole pi-bridge
    # directory, a user's tool configuration, or files discovered in the working directory.
    sys.path.insert(0, str(ROOT))
    try:
        import mentor
        records, assets = mentor.load_practices(ROOT / "web/practice")
    finally:
        sys.path.pop(0)
    if not records or not assets:
        raise RuntimeError("Empty practice catalog")
    appdata = bundle / "_internal"
    files = ["SKILL.md", "web/index.html", "web/style.css", "web/mentor-mark.png", "web/app.js", "web/inspector.js",
             "web/plan-demo.js", "web/plan.js", "web/practice.js", "web/wp.js",
             "web/capture-region.js", "web/layout-crop.js",
             "web/practice/verified.json", "pi-bridge/bridge.mjs", "pi-bridge/package.json",
             "pi-bridge/package-lock.json"]
    files += [file.relative_to(ROOT).as_posix() for file, _ in assets.values()]
    if (ROOT / "references/tool-guide.md").is_file():
        files.append("references/tool-guide.md")
    for name in files:
        source = (ROOT / name).resolve(strict=True)
        if not source.is_relative_to(ROOT):
            raise ValueError("Unapproved asset location")
        add(source, appdata / name)
    for name in ("challenge.txt", "reference.md"):
        add(ROOT / "examples/guided-plans" / name, bundle / "examples" / name)
    add(ROOT / "web/practice/files/mentor.png", bundle / "examples/mentor.png")
    add(HERE / "START-HERE.txt", bundle / "START-HERE.txt")
    licenses = bundle / "licenses"
    add(Path(sys.base_prefix) / "LICENSE.txt", licenses / "Python-and-included-components.txt")
    # Official Windows Python releases with Tcl/Tk 9 use zipped script libraries,
    # each of which ships the exact notice for those particular binaries.
    for name in ("tcl", "tk"):
        for library in sorted((Path(sys.base_prefix) / "tcl").glob(f"lib{name}*.zip")):
            with zipfile.ZipFile(library) as z:
                member = f"{name}_library/license.terms"
                (licenses / f"{name}-license.terms").write_bytes(z.read(member))
    pyi = distribution("pyinstaller")
    copying = next((p for p in pyi.files or [] if p.name == "COPYING.txt"), None)
    if not copying:
        raise FileNotFoundError("PyInstaller license not found in its installed distribution.")
    add(pyi.locate_file(copying), licenses / "PyInstaller-COPYING.txt")
    if (iscc.parent / "license.txt").is_file():
        add(iscc.parent / "license.txt", licenses / "Inno-Setup.txt")


def version_resource(version):
    tup = (*map(int, version.split(".")), 0)
    fields = {"FileDescription": "CTF Vision Mentor desktop workbench", "FileVersion": version,
              "InternalName": APP, "OriginalFilename": APP + ".exe",
              "ProductName": "CTF Vision Mentor", "ProductVersion": version}
    entries = ",".join(f"StringStruct({k!r},{v!r})" for k, v in fields.items())
    return (f"VSVersionInfo(ffi=FixedFileInfo(filevers={tup},prodvers={tup},"
            "mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),"
            f"kids=[StringFileInfo([StringTable('040904B0',[{entries}])]),"
            "VarFileInfo([VarStruct('Translation',[1033,1200])])])")


def check_gui_x64(file):
    with file.open("rb") as reader:
        if reader.read(2) != b"MZ":
            raise ValueError("Missing PE header")
        reader.seek(0x3c)
        offset, = struct.unpack("<I", reader.read(4))
        reader.seek(offset)
        if reader.read(6) != b"PE\x00\x00\x64\x86":
            raise ValueError("Launcher is not an x64 executable")
        reader.seek(offset + 24 + 68)
        if reader.read(2) != b"\x02\x00":
            raise ValueError("Launcher is not a GUI executable")


def sha(file):
    with file.open("rb") as reader:
        return hashlib.file_digest(reader, "sha256").hexdigest()


def build(opts):
    if os.name != "nt" or struct.calcsize("P") != 8 or sys.version_info[:2] not in ((3, 12), (3, 14)):
        raise SystemExit("Use 64-bit Windows CPython 3.12 or 3.14 to build this package.")
    version = opts.version
    if not re.fullmatch(r"(?:0|[1-9]\d{0,4})\.(?:0|[1-9]\d{0,4})\.(?:0|[1-9]\d{0,4})", version) or max(map(int, version.split("."))) > 65535:
        raise SystemExit("Expected a three-component Windows version, e.g. 0.5.1.")
    iscc = compiler(opts.iscc)
    out = Path(opts.output or ROOT / "dist/windows" / f"v{version}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit(f"Output directory must be empty: {out}")
    scratch = (ROOT / "build/windows").resolve()
    if not scratch.is_relative_to(ROOT):
        raise SystemExit("Build directory is outside the checkout.")
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch, prefix="stage-") as temp:
        stage = Path(temp)
        artifacts = stage / "artifacts"
        artifacts.mkdir()
        info = stage / "versioninfo.txt"
        info.write_text(version_resource(version), encoding="utf-8")
        env = os.environ.copy()
        env["PYINSTALLER_CONFIG_DIR"] = str(stage / "pyi-cache")
        subprocess.run([sys.executable, "-m", "PyInstaller", "--onedir", "--windowed",
                        "--noupx", "--name", APP, "--version-file", str(info), "--icon", str(HERE / "art/mentor.ico"),
                        "--workpath", str(stage / "work"), "--distpath", str(stage / "dist"),
                        "--specpath", str(stage), str(ROOT / "windows_launcher.py")],
                       cwd=ROOT, env=env, check=True)
        bundle = stage / "dist" / APP
        launcher = bundle / f"{APP}.exe"
        check_gui_x64(launcher)
        stage_data(bundle, iscc)
        from desktop_host_build import build_host
        build_host(bundle / "_internal" / "desktop")
        # A random cwd exercises resource discovery independent of shortcuts. No model call.
        probe_env = {k: v for k, v in os.environ.items() if not k.upper().startswith("MENTOR_")}
        subprocess.run([str(launcher), "--self-test"], cwd=stage, env=probe_env,
                       check=True, timeout=60)
        base = f"ctf-vision-mentor-v{version}-windows-x64"
        archive = artifacts / f"{base}-portable.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
            for file in sorted(bundle.rglob("*")):
                if file.is_file():
                    z.write(file, file.relative_to(bundle.parent).as_posix())
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:
                raise ValueError("Portable ZIP verification failed")
        subprocess.run([str(iscc), f"/DAppVersion={version}", f"/DBundleDir={bundle}",
                        f"/DArtifactsDir={artifacts}", str(HERE / "installer.iss")], check=True)
        setup = artifacts / f"{base}-setup.exe"
        with setup.open("rb") as stream:
            if stream.read(2) != b"MZ":
                raise ValueError("Setup is not an executable")
        manifest = artifacts / "SHA256SUMS.txt"
        manifest.write_bytes("".join(f"{sha(f)}  {f.name}\n" for f in [archive, setup]).encode("ascii"))
        for file in (archive, setup, manifest):
            # Fail instead of silently replacing an artifact generated by a competing build.
            with file.open("rb") as inp, (out / file.name).open("xb") as dest:
                shutil.copyfileobj(inp, dest)
        print(f"Windows artifacts: {out}\n{manifest.read_text(encoding='ascii')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--iscc")
    parser.add_argument("--output")
    build(parser.parse_args())
