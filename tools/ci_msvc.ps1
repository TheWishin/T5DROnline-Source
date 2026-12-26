# The headers, libraries and Windows SDK from the installed x64 build tools.
# Calling vcvars directly avoids a JavaScript action's Node runtime dependency.
$ErrorActionPreference = 'Stop'
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
$installation = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if ($LASTEXITCODE -ne 0 -or -not $installation) { throw 'No x64 MSVC build tools found' }
$vcvars = Join-Path $installation 'VC/Auxiliary/Build/vcvars64.bat'
if (-not (Test-Path -LiteralPath $vcvars)) { throw "No vcvars64.bat at $vcvars" }
$lines = & $env:COMSPEC /d /c "call `"$vcvars`" >nul && set"
if ($LASTEXITCODE -ne 0) { throw "vcvars64 failed: $LASTEXITCODE" }
foreach ($line in $lines) {
    if ($line -match '^([^=]+)=(.*)$') {
        $name, $value = $Matches[1], $Matches[2]
        if ([Environment]::GetEnvironmentVariable($name, 'Process') -cne $value) {
            [Environment]::SetEnvironmentVariable($name, $value, 'Process')
            Add-Content -LiteralPath $env:GITHUB_ENV -Value "$name=$value"
        }
    }
}
