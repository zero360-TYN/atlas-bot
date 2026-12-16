# Ensure the project's local .venv pip is used
$pipPath = ".\.venv\Scripts\pip.exe"

if (-Not (Test-Path $pipPath)) {
    Write-Host "Error: .venv\Scripts\pip.exe not found. Make sure you run this script from the project root." -ForegroundColor Red
    exit 1
}

Write-Host "Exporting dependencies from .venv..." -ForegroundColor Cyan

# Freeze dependencies and append Python >= 3.13 environment marker to audioop-lts
$packages = & $pipPath freeze --no-cache-dir | ForEach-Object {
    if ($_ -match "^audioop-lts==") {
        "${_}; python_version >= `"3.13`""
    } else {
        $_
    }
}

# Write to requirements.txt using clean UTF-8 without BOM
$utf8NoBom = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllLines("$PWD\requirements.txt", $packages, $utf8NoBom)

Write-Host "Success: requirements.txt updated (clean UTF-8 without BOM + cross-version marker applied)." -ForegroundColor Green