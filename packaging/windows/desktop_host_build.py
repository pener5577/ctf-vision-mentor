"""Build the x64 desktop window; no NuGet, Visual Studio or runtime install is needed.

The SDK is only a build input. Set MENTOR_WEBVIEW2_NUPKG to a pre-fetched copy
for a fully offline build; otherwise cache the pinned NuGet package in build/.
"""
import argparse
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.request import urlopen
import zipfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VERSION = "1.0.3537.50"
NAME = f"microsoft.web.webview2.{VERSION}.nupkg"
URL = f"https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{VERSION}/{NAME}"
SIZE = 8957746
SHA256 = "5ea526bbd728adda0da4d31219267e96460494a427e4894c4e09d9f320f4b9aa"
CORE = "Microsoft.Web.WebView2.Core.dll"
FORMS = "Microsoft.Web.WebView2.WinForms.dll"
LOADER = "runtimes/win-x64/native/WebView2Loader.dll"


def verify(data):
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"WebView2 SDK does not match the pinned {NAME} (SHA256 {SHA256}).")
    return data


def load_sdk():
    override = os.environ.get("MENTOR_WEBVIEW2_NUPKG")
    path = Path(override) if override else ROOT / "build" / "webview2" / NAME
    if override or path.exists():
        with path.open("rb") as stream:
            return verify(stream.read(SIZE + 1))
    # This is the only network operation, at build time only. Never execute
    # NuGet scripts or extract arbitrary members of the archive.
    try:
        with urlopen(URL, timeout=45) as response:
            data = verify(response.read(SIZE + 1))
    except OSError as exc:
        raise RuntimeError(f"Cannot fetch pinned SDK. Set MENTOR_WEBVIEW2_NUPKG to a local copy of {URL}.") from exc
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return data


def build_host(output: Path) -> Path:
    """Write the desktop host and its allowlisted redistributables to output."""
    if os.name != "nt":
        raise OSError("Windows x64 with .NET Framework 4.6.2+ is required.")
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not compiler.is_file():
        raise FileNotFoundError("Windows x64 .NET Framework C# compiler not found: " + str(compiler))
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(load_sdk())) as sdk:
        for name, dest in [
            (f"lib/net462/{CORE}", CORE), (f"lib/net462/{FORMS}", FORMS),
            (LOADER, LOADER), ("LICENSE.txt", "licenses/WebView2-SDK-LICENSE.txt"),
            ("NOTICE.txt", "licenses/WebView2-SDK-NOTICE.txt"),
        ]:
            target = output / dest
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(sdk.read(name))

    exe = output / "MentorWindow.exe"
    args = [str(compiler), "/nologo", "/optimize+", "/codepage:65001", "/platform:x64",
            "/target:winexe", f"/out:{exe}", "/reference:System.dll,System.Core.dll,System.Drawing.dll,System.Windows.Forms.dll",
            f"/reference:{output / CORE}", f"/reference:{output / FORMS}"]
    icon = HERE / "art/mentor.ico"
    if icon.is_file():
        args.append(f"/win32icon:{icon}")
    subprocess.run([*args, str(HERE / "desktop-host/MentorWindow.cs")], cwd=HERE, check=True)
    return exe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for MentorWindow.exe and its libraries")
    print(build_host(parser.parse_args().output))
