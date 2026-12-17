param()

$ErrorActionPreference = "Stop"

function Get-RepoRoot {
    return (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}

function Get-SublimePackagesDir {
    $appData = [Environment]::GetFolderPath("ApplicationData")
    $candidates = @(
        (Join-Path $appData "Sublime Text\Packages"),
        (Join-Path $appData "Sublime Text 3\Packages")
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    return $null
}

function Add-UserPathEntry {
    param([string]$Entry)

    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($null -eq $userPath) { $userPath = "" }

    $parts = @()
    if ($userPath.Trim().Length -gt 0) {
        $parts = $userPath -split ";" | Where-Object { $_ -and $_.Trim().Length -gt 0 }
    }

    $normalizedEntry = $Entry.TrimEnd("\")
    $filtered = New-Object System.Collections.Generic.List[string]
    $seen = @{}

    foreach ($part in $parts) {
        $norm = $part.Trim().TrimEnd("\")
        $key = $norm.ToLowerInvariant()
        if ($key -eq "c:\cp") {
            continue
        }
        if ($key -eq $normalizedEntry.ToLowerInvariant()) {
            continue
        }
        if (-not $seen.ContainsKey($key)) {
            $seen[$key] = $true
            $filtered.Add($part.Trim())
        }
    }

    $filtered.Add($Entry)

    $newPath = ($filtered.ToArray() -join ";")
    if ($newPath -ne $userPath) {
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        Write-Host "[PATH] Updated User PATH."
    } else {
        Write-Host "[PATH] User PATH already up to date."
    }

    $procParts = @()
    $procPath = $env:Path
    if ($procPath) {
        $procParts = $procPath -split ";" | Where-Object { $_ -and $_.Trim().Length -gt 0 }
    }
    $procHasEntry = $false
    foreach ($p in $procParts) {
        if ($p.Trim().TrimEnd("\").ToLowerInvariant() -eq $normalizedEntry.ToLowerInvariant()) {
            $procHasEntry = $true
            break
        }
    }
    if (-not $procHasEntry) {
        $env:Path = "$Entry;$env:Path"
    }
}

function Ensure-Config {
    param([string]$RepoRoot)

    $configDir = Join-Path $env:USERPROFILE ".cp-toolkit"
    $configPath = Join-Path $configDir "config.json"
    $examplePath = Join-Path $RepoRoot "templates\config.example.json"

    if (-not (Test-Path $configDir)) {
        New-Item -ItemType Directory -Path $configDir -Force | Out-Null
    }

    if (Test-Path $configPath) {
        Write-Host "[CONFIG] Existing config preserved: $configPath"
        return
    }

    Copy-Item $examplePath $configPath
    Write-Host "[CONFIG] Created config: $configPath"
}

function Backup-LegacySublimeFiles {
    param([string]$PackagesDir)

    $userDir = Join-Path $PackagesDir "User"
    $backupDir = Join-Path $userDir "_cp_backup"
    $names = @(
        "cp_runner.py",
        "cp_terminus_run.py",
        "CP20Judge.sublime-build",
        "CP20.sublime-build",
        "CF Submit.sublime-build"
    )

    $toBackup = @()
    foreach ($name in $names) {
        $path = Join-Path $userDir $name
        if (Test-Path $path) {
            $toBackup += $path
        }
    }

    if ($toBackup.Count -eq 0) {
        Write-Host "[SUBLIME] No legacy standalone files found to back up."
        return
    }

    if (-not (Test-Path $backupDir)) {
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
    }

    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    foreach ($path in $toBackup) {
        $name = Split-Path $path -Leaf
        $dest = Join-Path $backupDir ("{0}.{1}.bak" -f $name, $stamp)
        Move-Item -Path $path -Destination $dest -Force
        Write-Host "[SUBLIME] Backed up $name -> $dest"
    }
}

function Install-SublimePackage {
    param([string]$RepoRoot)

    $packagesDir = Get-SublimePackagesDir
    if (-not $packagesDir) {
        Write-Warning "[SUBLIME] Sublime Text Packages directory not found. Skipping Sublime integration."
        Write-Warning "          Install Sublime Text, then rerun scripts/install.bat."
        return
    }

    $source = Join-Path $RepoRoot "integrations\sublime"
    $linkPath = Join-Path $packagesDir "CP-Toolkit"

    Backup-LegacySublimeFiles -PackagesDir $packagesDir

    if (Test-Path $linkPath) {
        $item = Get-Item $linkPath -Force
        $isReparse = ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0
        if ($isReparse) {
            Remove-Item -Path $linkPath -Force
            Write-Host "[SUBLIME] Removed existing junction: $linkPath"
        } else {
            $backup = "$linkPath.backup"
            if (Test-Path $backup) {
                $backup = "$linkPath.backup-" + (Get-Date -Format "yyyyMMdd-HHmmss")
            }
            Move-Item -Path $linkPath -Destination $backup -Force
            Write-Host "[SUBLIME] Existing CP-Toolkit folder moved to: $backup"
        }
    }

    New-Item -ItemType Junction -Path $linkPath -Target $source | Out-Null
    Write-Host "[SUBLIME] Installed package junction: $linkPath -> $source"
}

$repoRoot = Get-RepoRoot
$binDir = Join-Path $repoRoot "bin"

Write-Host "== cp-sublime-toolkit installer =="
Write-Host "[INFO] Repo: $repoRoot"

Add-UserPathEntry -Entry $binDir
Ensure-Config -RepoRoot $repoRoot
Install-SublimePackage -RepoRoot $repoRoot

Write-Host ""
Write-Host "Done."
Write-Host "- Open a new terminal to pick up PATH changes."
Write-Host "- In Sublime Text: Tools -> Build System -> CP20Judge"
Write-Host "- Commands: run <file.cpp> and submit <file.cpp>"
