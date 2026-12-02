"""Start Coffee RO and apply a GitHub release without replacing local data."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
UPDATES = ROOT / "var" / "updates"
API = "https://api.github.com/repos/Donkuuu/donku-surviors/releases"
ARCHIVE = "coffee-ro.zip"
MAX_ARCHIVE = 1024**3
COMPOSE = ["docker", "compose"]
WINDOWS_DEVICE = re.compile(r"(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", re.I)


def version(tag):
    match = re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag)
    if not match:
        raise ValueError("Expected a release tag such as v1.0.0.")
    return tuple(map(int, match.groups()))


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        if url.scheme != "https" or url.hostname not in {
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        }:
            raise ValueError("Unexpected GitHub download destination.")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected:
            redirected.remove_header("Authorization")
        return redirected


def github(path, accept):
    headers = {"Accept": accept, "User-Agent": "Coffee-RO-Updater"}
    request = urllib.request.Request(API + path, headers=headers)
    if token := os.environ.get("GH_TOKEN"):
        request.add_unredirected_header("Authorization", "Bearer " + token)
    return urllib.request.build_opener(ReleaseRedirect()).open(request, timeout=8)


def download_asset(tag, asset_id):
    if os.environ.get("GH_TOKEN"):
        return github(f"/assets/{asset_id}", "application/octet-stream")
    url = f"https://github.com/Donkuuu/donku-surviors/releases/download/{tag}/{ARCHIVE}"
    return urllib.request.build_opener(ReleaseRedirect()).open(url, timeout=8)


def latest_release():
    try:
        with github("/latest", "application/vnd.github+json") as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def install_release(release):
    tag = release["tag_name"]
    version(tag)
    asset = next((asset for asset in release["assets"] if asset["name"] == ARCHIVE), None)
    if not asset or type(asset.get("id")) is not int:
        raise ValueError(f"{tag} does not include {ARCHIVE}.")
    size, digest = asset.get("size"), asset.get("digest")
    if type(size) is not int or not 0 < size <= MAX_ARCHIVE:
        raise ValueError("Unexpected release download size.")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("The release is missing its GitHub SHA-256 digest.")

    target = UPDATES / tag
    if target.is_dir() and (target / "coffee-version.txt").read_text().strip() == tag:
        return target

    print(f"Downloading Coffee RO {tag}...", flush=True)
    with tempfile.TemporaryDirectory(dir=UPDATES) as temp:
        staging = Path(temp)
        archive = staging / ARCHIVE
        checksum = hashlib.sha256()
        downloaded = 0
        with download_asset(tag, asset["id"]) as response:
            with archive.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    downloaded += len(chunk)
                    if downloaded > size:
                        raise ValueError("Release download exceeded its declared size.")
                    checksum.update(chunk)
                    output.write(chunk)
        if downloaded != size or "sha256:" + checksum.hexdigest() != digest:
            raise ValueError("Release size or checksum did not match GitHub.")
        extracted = staging / "release"
        extract_release(archive, extracted)
        if (extracted / "coffee-version.txt").read_text().strip() != tag:
            raise ValueError("The package version does not match the release tag.")
        os.replace(extracted, target)
    return target


def extract_release(archive, destination):
    with zipfile.ZipFile(archive) as package:
        entries = package.infolist()
        if sum(entry.file_size for entry in entries) > 2 * MAX_ARCHIVE:
            raise ValueError("The extracted release would be too large.")
        for entry in entries:
            name = entry.filename
            path = PurePosixPath(name)
            if (not path.parts or path.parts[0] != "coffee-ro" or
                    any(part == ".." or part.endswith((" ", ".")) for part in path.parts) or
                    "\\" in name or ":" in name or (entry.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError("Unexpected path in the release archive.")
            parts = path.parts[1:]
            if not parts and not entry.is_dir():
                raise ValueError("Unexpected file at the archive root.")
            if parts and (parts[0].lower() in {".env", ".git", "var"} or
                          any(WINDOWS_DEVICE.fullmatch(part) for part in parts)):
                raise ValueError("Unexpected local data in the release archive.")
            target = destination.joinpath(*parts)
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with package.open(entry) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output)


@contextmanager
def update_lock():
    UPDATES.mkdir(parents=True, exist_ok=True)
    with (UPDATES / "launch.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def release_image(release):
    return f"coffee-survivors-release:{release.name}"


def compose_for(release):
    if release == ROOT:
        return COMPOSE
    override = release / "web-override.json"
    override.write_text(json.dumps({"services": {"web": {
        "image": release_image(release),
        "build": {"context": str(release)},
        "volumes": [{"type": "bind", "source": str(release / "client"), "target": "/app/client", "read_only": True}],
    }}}), encoding="utf-8")
    compose = COMPOSE + ["-f", "compose.yaml"]
    for name in ("compose.override.yaml", "compose.override.yml",
                 "docker-compose.override.yml", "docker-compose.override.yaml"):
        if (ROOT / name).is_file():
            compose += ["-f", name]
            break
    compose += ["-f", str(override)]

    def project_config(command):
        config = json.loads(subprocess.check_output(command + ["config", "--format", "json"], cwd=ROOT))
        web = config["services"]["web"]
        # The update only replaces the image, build directory and client mount.
        web.pop("image", None)
        web["build"].pop("context", None)
        web["volumes"] = [volume for volume in web["volumes"] if volume["target"] != "/app/client"]
        return config

    if project_config(compose) != project_config(COMPOSE):
        raise ValueError("The release would change this installation's Compose settings.")
    return compose


def prepare(release):
    subprocess.run([sys.executable, "-X", "utf8", "scripts/prepare-client.py"], cwd=release, check=True)


def start_web(release, *, prepared=False):
    # Previously installed release files are immutable. Reuse their image
    # on normal launches, rebuilding if Docker's image cache was cleared.
    needs_build = prepared or release == ROOT or subprocess.run(
        ["docker", "image", "inspect", release_image(release)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode != 0
    if needs_build and not prepared:
        prepare(release)
    compose = compose_for(release)
    build_option = "--build" if needs_build else "--no-build"
    subprocess.run(compose + ["up", "-d", "--no-deps", build_option, "--wait", "web"], cwd=ROOT, check=True)
    probe = (
        "import json,time,urllib.request\n"
        "for attempt in range(30):\n"
        " try:\n"
        "  with urllib.request.urlopen('http://127.0.0.1:8786/api/health',timeout=2) as reply:\n"
        "   if json.load(reply).get('ok') is True: break\n"
        " except OSError: pass\n"
        " time.sleep(1)\n"
        "else: raise SystemExit('Coffee RO health check failed')\n"
    )
    try:
        subprocess.run(compose + ["exec", "-T", "web", "python", "-c", probe], cwd=ROOT, check=True)
    except subprocess.CalledProcessError:
        # Preserve the existing startup recovery for a proven password mismatch.
        recovery = ROOT / "scripts" / "repair-db.py"
        if not recovery.is_file() or "--startup" not in recovery.read_text(encoding="utf-8"):
            raise
        subprocess.run([sys.executable, "-X", "utf8", str(recovery), "--startup", *compose[len(COMPOSE):]],
                       cwd=ROOT, check=True)


def active_release(state, base_version):
    if state.is_file():
        tag = state.read_text().strip()
        try:
            cached_version = version(tag)
        except ValueError:
            return ROOT
        if cached_version >= base_version and (UPDATES / tag / "coffee-version.txt").is_file():
            return UPDATES / tag
    return ROOT


def launch(skip_update):
    with update_lock():
        state = UPDATES / "active-version.txt"
        base_file = ROOT / "coffee-version.txt"
        base_version = version(base_file.read_text().strip()) if base_file.is_file() else (0, 0, 0)
        current = active_release(state, base_version)
        installed = base_version if current == ROOT else version(current.name)
        candidate = None
        if not skip_update:
            try:
                release = latest_release()
                if release and version(release["tag_name"]) > installed:
                    candidate = install_release(release)
                    prepare(candidate)
            except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
                print(f"Update unavailable. Starting the installed version. ({error})", file=sys.stderr)
                candidate = None

        subprocess.run(COMPOSE + ["up", "-d", "--wait", "db"], cwd=ROOT, check=True)
        if candidate is not None:
            try:
                start_web(candidate, prepared=True)
                pending = state.with_suffix(".tmp")
                pending.write_text(candidate.name + "\n", encoding="utf-8")
                os.replace(pending, state)
            except (OSError, ValueError, subprocess.CalledProcessError) as error:
                print(f"Update failed. Restoring the previous game version. ({error})", file=sys.stderr)
            else:
                print(f"Coffee RO updated to {candidate.name}.")
                return
        start_web(current)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use the currently installed version.")
    args = parser.parse_args()
    try:
        launch(args.offline or os.environ.get("COFFEE_SKIP_UPDATE") == "1")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Coffee RO startup failed: {error}")
