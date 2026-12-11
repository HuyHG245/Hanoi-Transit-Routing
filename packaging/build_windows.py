"""Build an unsigned Windows x64 EXE and verify the executable before packaging."""
from pathlib import Path
import argparse
import hashlib
import os
import platform
import shutil
import struct
import subprocess
import sys
import zipfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'Hanoi-Transit-Routing'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-bundle-network", action="store_true", help="Exclude data from the public EXE; local network required for the build smoke test.")
    parser.add_argument("--no-embed-key", action="store_true", help="Build without the short-term demo credential.")
    options = parser.parse_args()
    if sys.platform != 'win32' or struct.calcsize('P') != 8 or platform.machine().lower() not in ('amd64', 'x86_64'):
        raise SystemExit('Build this Windows x64 package on Windows x64 using 64-bit Python.')
    os.chdir(ROOT)
    network = ROOT / 'data/processed/network.json'
    if not network.is_file():
        raise SystemExit('Missing network.json. Run build_data.bat with the six source files first.')
    build = ROOT / 'build' / 'desktop'
    dist = ROOT / 'dist' / 'desktop'
    release = ROOT / 'release'
    build.mkdir(parents=True, exist_ok=True)
    dist.mkdir(parents=True, exist_ok=True)
    release.mkdir(parents=True, exist_ok=True)
    assets = [p for p in (ROOT/'app').iterdir() if p.is_file() and p.suffix in ('.html','.js','.css','.png','.webmanifest')]
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed', '--collect-all', 'webview', '--noupx', '--name', NAME, '--paths', str(ROOT), '--workpath', str(build), '--distpath', str(dist), '--specpath', str(build), '--icon', str(ROOT/'packaging/app.ico')]
    for p in sorted(assets):
        args.extend(['--add-data', f'{p}:app'])
    if not options.no_bundle_network:
        args += ['--add-data', f'{network}:data/processed']
    # Demo credential is staged outside source and deleted even if the build fails.
    sys.path.insert(0,str(ROOT))
    from src.cau_hinh_demo import doc_khoa_tomtom
    key=doc_khoa_tomtom(ROOT)
    with tempfile.TemporaryDirectory(prefix='htr-demo-') as temporary:
        if not options.no_embed_key:
            if not key:raise SystemExit('Missing TOMTOM_API_KEY in .env. Use --no-embed-key for a key-free build.')
            keyfile=Path(temporary)/'demo_tomtom_key.txt';keyfile.write_text(key,encoding='utf-8')
            args.extend(['--add-data',f'{keyfile}:.'])
        subprocess.run(args+[str(ROOT/'desktop_launcher.py')], check=True)
    print('Demo API credential embedded.' if not options.no_embed_key else 'Key-free EXE built.')
    exe = dist / (NAME + '.exe')
    if not exe.is_file():
        raise RuntimeError('Build did not create the expected EXE')
    # Run in a separate working directory to verify it does not depend on source files.
    smoke = [str(exe), '--self-test']
    if not options.no_embed_key:smoke.append('--require-demo-key')
    if options.no_bundle_network:
        smoke += ['--network', str(network)]
    subprocess.run(smoke, cwd=dist, check=True, timeout=180)
    print('Packaged API self-test passed; open the EXE to verify the GUI separately.')
    stage = build / 'release-staging'
    stage.mkdir(exist_ok=True)
    shutil.copy2(exe, stage/exe.name)
    shutil.copy2(ROOT/'.env.example', stage/'.env.example')
    shutil.copy2(ROOT/'packaging/README-Windows.txt', stage/'README-Windows.txt')
    shutil.copy2(ROOT/'docs/data_sources.md', stage/'DATA-SOURCES.md')
    if options.no_bundle_network:
        readme = stage/'README-Windows.txt'
        readme.write_text(readme.read_text(encoding='utf-8').replace('The EXE includes the preprocessed Hanoi network. Data permissions must\nbe checked before redistributing it. See DATA-SOURCES.md.', 'This EXE excludes the network. Obtain authorized source data and build\nnetwork.json, then place it in data/processed/ beside the EXE. See DATA-SOURCES.md.'), encoding='utf-8')
    suffix = '-Windows-x64-NoData.zip' if options.no_bundle_network else '-Windows-x64.zip'
    target = release / (NAME + suffix)
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in (exe.name,'.env.example','README-Windows.txt','DATA-SOURCES.md'):
            z.write(stage/name, name)
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise RuntimeError('Release ZIP integrity check failed')
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix('.zip.sha256').write_text(f'{digest}  {target.name}\n', encoding='ascii')
    print('Verified Windows release:', target)
    # Demo EXE may already contain the explicitly requested short-term key. If configured, prepare
    # a separate personal package and configure the directly launched EXE.
    local_env = ROOT / '.env'
    private_target = release / (NAME + suffix.replace('.zip', '-Personal.zip'))
    key = ''
    if local_env.is_file():
        for line in local_env.read_text(encoding='utf-8-sig').splitlines():
            name, sep, value = line.partition('=')
            if sep and name.strip() == 'TOMTOM_API_KEY':
                key = value.strip().strip('"\'')
                break
    if key and key not in ('YOUR_API_KEY', 'API_KEY_CUA_BAN'):
        # Only write the API credential, never unrelated variables from .env.
        config = 'TOMTOM_API_KEY=' + key + '\n'
        (dist / '.env').write_text(config, encoding='utf-8')
        with zipfile.ZipFile(private_target, 'w', zipfile.ZIP_DEFLATED) as z:
            for name in (exe.name, '.env.example', 'README-Windows.txt', 'DATA-SOURCES.md'):
                z.write(stage/name, name)
            z.writestr('.env', config)
        with zipfile.ZipFile(private_target) as z:
            if z.testzip() is not None:
                raise RuntimeError('Personal ZIP integrity check failed')
        digest = hashlib.sha256(private_target.read_bytes()).hexdigest()
        private_target.with_suffix('.zip.sha256').write_text(f'{digest}  {private_target.name}\n', encoding='ascii')
        print('Personal package (contains private configuration; do not publish):', private_target)
    else:
        print('No local API configuration supplied.')


if __name__ == '__main__':
    main()
