# Shared by both Windows CI jobs. fetch_llvm.py is also the release workflow's
# downloader: its version and SHA-256 pin are the only toolchain definition.
# Use a stable path for sccache's compiler identity; no installed tree is cached.
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath($env:GITHUB_WORKSPACE).TrimEnd('\', '/')
$dest = [IO.Path]::GetFullPath((Join-Path $workspace 'build/ci-llvm'))
if (-not $dest.StartsWith($workspace + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'LLVM extraction path escapes the workspace'
}
python tools/fetch_llvm.py --dest $dest
if ($LASTEXITCODE -ne 0) { throw 'Pinned LLVM verification/extraction failed' }
$bin = Join-Path $dest 'bin'
$compiler = Join-Path $bin 'clang-cl.exe'
$env:CLANG_CL = $compiler
$env:CC_CLANG_CL = $compiler
$env:PATH = "$bin;$env:PATH"
Add-Content -LiteralPath $env:GITHUB_ENV -Value "CLANG_CL=$compiler"
Add-Content -LiteralPath $env:GITHUB_ENV -Value "CC_CLANG_CL=$compiler"
Add-Content -LiteralPath $env:GITHUB_PATH -Value $bin
& $compiler --version
if ($LASTEXITCODE -ne 0) { throw 'Pinned clang-cl is not executable' }
