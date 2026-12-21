# Run next to every numbered part. The complete ISO is never overwritten.
$ErrorActionPreference = 'Stop'
$image = '@IMAGE@'
$expected = '@SHA256@'
$parts = @(
@HASHES@
)
$destination = Join-Path $PSScriptRoot $image
if (Test-Path -LiteralPath $destination) { throw "$image already exists." }
$tempFile = Join-Path $PSScriptRoot ([IO.Path]::GetRandomFileName())
$stream = [IO.File]::Open($tempFile, 'CreateNew', 'Write', 'None')
try {
    try {
        for ($i = 0; $i -lt $parts.Count; $i++) {
            $name = '{0}.{1:000}' -f $image, ($i + 1)
            $path = Join-Path $PSScriptRoot $name
            Write-Host "Checking $name"
            $file = Get-Item -LiteralPath $path
            if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Expected a regular file for $name"
            }
            if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $parts[$i]) {
                throw "Checksum mismatch for $name"
            }
            $part = [IO.File]::OpenRead($path)
            try { $part.CopyTo($stream) } finally { $part.Dispose() }
        }
    } finally { $stream.Dispose() }
    if ((Get-FileHash -LiteralPath $tempFile -Algorithm SHA256).Hash -ne $expected) {
        throw 'The combined ISO does not match its SHA-256 checksum.'
    }
    [IO.File]::Move($tempFile, $destination)
    Write-Host "Reassembled $image. SHA-256 matches. This preview is unsigned."
} finally {
    if ([IO.File]::Exists($tempFile)) { [IO.File]::Delete($tempFile) }
}
