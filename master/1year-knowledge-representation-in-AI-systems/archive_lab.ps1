
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$LabNumber
)

$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.IO.Compression.FileSystem

$srcEncoding = [System.Text.Encoding]::GetEncoding(1251)
$dstEncoding = New-Object System.Text.UTF8Encoding $false

$baseDir = $PSScriptRoot
$labDir  = Join-Path $baseDir "lab-$LabNumber"

if (-not (Test-Path -LiteralPath $labDir -PathType Container)) {
    Write-Host "Folder not found: $labDir"
    exit 1
}

$archivePath = Join-Path $baseDir "lab-$LabNumber.zip"
if (Test-Path -LiteralPath $archivePath) {
    Remove-Item -LiteralPath $archivePath -Force
}

$zip = [System.IO.Compression.ZipFile]::Open($archivePath, 'Create')
try {
    Get-ChildItem -LiteralPath $labDir -Recurse -File | ForEach-Object {
        $relPath = $_.FullName.Substring($labDir.Length).TrimStart('\', '/') -replace '\\', '/'

        if ($relPath -match '\.clp$') {
            $relPath = [System.IO.Path]::ChangeExtension($relPath, '.txt')
        }

        $text  = [System.IO.File]::ReadAllText($_.FullName, $srcEncoding)
        $bytes = $dstEncoding.GetBytes($text)

        $entry = $zip.CreateEntry($relPath, [System.IO.Compression.CompressionLevel]::Optimal)
        $stream = $entry.Open()
        try {
            $stream.Write($bytes, 0, $bytes.Length)
        }
        finally {
            $stream.Dispose()
        }
    }
}
finally {
    $zip.Dispose()
}

Write-Host "Archive created: $archivePath"