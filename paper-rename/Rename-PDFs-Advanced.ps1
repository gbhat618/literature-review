# Advanced PDF Renaming Script using .NET PDF reading
# Renames PDFs to format: "<First author last name> et al., <publication year>.pdf"

param(
    [string]$FolderPath = ".",
    [switch]$WhatIf = $false,
    [switch]$Recursive = $false,
    [switch]$ShowMetadata = $false
)

# Function to extract PDF metadata using .NET
function Get-PDFMetadataUsingDotNet {
    param([string]$FilePath)
    
    try {
        Add-Type -AssemblyName System.Drawing
        $pdfBytes = [System.IO.File]::ReadAllBytes($FilePath)
        
        # Try to find common PDF metadata markers
        $text = [System.Text.Encoding]::UTF8.GetString($pdfBytes)
        
        $metadata = @{
            Authors = $null
            Title = $null
            CreationDate = $null
            Year = $null
        }
        
        # Look for /Author
        if ($text -match '/Author\s*\(([^)]+)\)') {
            $metadata.Authors = $Matches[1]
        }
        elseif ($text -match '/Author\s*<([^>]+)>') {
            $metadata.Authors = [System.Text.Encoding]::UTF8.GetString(
                [System.Convert]::FromHexString($Matches[1].Replace(' ', ''))
            )
        }
        
        # Look for /Title
        if ($text -match '/Title\s*\(([^)]+)\)') {
            $metadata.Title = $Matches[1]
        }
        
        # Look for /CreationDate or /ModDate
        if ($text -match '/CreationDate\s*\(D:(\d{4})(\d{2})(\d{2})') {
            $metadata.Year = $Matches[1]
            $metadata.CreationDate = "$($Matches[1])-$($Matches[2])-$($Matches[3])"
        }
        elseif ($text -match '/ModDate\s*\(D:(\d{4})(\d{2})(\d{2})') {
            $metadata.Year = $Matches[1]
            $metadata.CreationDate = "$($Matches[1])-$($Matches[2])-$($Matches[3])"
        }
        
        return $metadata
    }
    catch {
        Write-Host "    Error reading PDF metadata: $($_.Exception.Message)" -ForegroundColor DarkRed
        return $null
    }
}

function Get-FirstAuthorLastName {
    param([string]$AuthorString)
    
    if ([string]::IsNullOrWhiteSpace($AuthorString)) {
        return $null
    }
    
    # Clean up common separators and encoding artifacts
    $AuthorString = $AuthorString -replace '\s*;\s*', ';' -replace '\s*,\s*', ',' -replace '\\', ''
    
    # Split by semicolon or pipe (common separators)
    $authors = $AuthorString -split '[;|]'
    
    if ($authors.Count -gt 0) {
        $firstAuthor = $authors[0].Trim()
        
        # Format 1: "LastName, FirstName" or "LastName, FirstName MiddleName"
        if ($firstAuthor -match '^([^,]+),') {
            return $Matches[1].Trim()
        }
        
        # Format 2: "FirstName LastName" - take last word
        $nameParts = $firstAuthor -split '\s+'
        if ($nameParts.Count -gt 0) {
            return $nameParts[-1].Trim()
        }
    }
    
    return $null
}

function Get-ValidFileName {
    param([string]$Name)
    
    $invalid = [System.IO.Path]::GetInvalidFileNameChars()
    $validName = $Name
    foreach ($char in $invalid) {
        $validName = $validName -replace [regex]::Escape($char), ''
    }
    
    $validName = $validName -replace '[<>:"/\\|?*]', ''
    $validName = $validName.Trim()
    
    return $validName
}

$pdfFiles = Get-ChildItem -Path $FolderPath -Filter "*.pdf" -Recurse:$Recursive -File

Write-Host "Found $($pdfFiles.Count) PDF files" -ForegroundColor Cyan
Write-Host ""

$successCount = 0
$skippedCount = 0
$failedCount = 0

foreach ($pdf in $pdfFiles) {
    Write-Host "Processing: $($pdf.Name)" -ForegroundColor Yellow
    
    try {
        $metadata = Get-PDFMetadataUsingDotNet -FilePath $pdf.FullName
        
        if ($ShowMetadata -and $metadata) {
            Write-Host "  Authors: $($metadata.Authors)" -ForegroundColor Gray
            Write-Host "  Title: $($metadata.Title)" -ForegroundColor Gray
            Write-Host "  Year: $($metadata.Year)" -ForegroundColor Gray
        }
        
        if (-not $metadata) {
            Write-Host "  WARNING: Could not read PDF metadata" -ForegroundColor Red
            $skippedCount++
            Write-Host ""
            continue
        }
        
        $lastNameFirstAuthor = Get-FirstAuthorLastName -AuthorString $metadata.Authors
        
        if (-not $lastNameFirstAuthor) {
            Write-Host "  WARNING: Could not extract author name" -ForegroundColor Red
            $skippedCount++
            Write-Host ""
            continue
        }
        
        if (-not $metadata.Year) {
            Write-Host "  WARNING: Could not extract publication year" -ForegroundColor Red
            $skippedCount++
            Write-Host ""
            continue
        }
        
        $newBaseName = "$lastNameFirstAuthor et al., $($metadata.Year)"
        $newBaseName = Get-ValidFileName -Name $newBaseName
        $newFileName = "$newBaseName.pdf"
        
        $newFilePath = Join-Path $pdf.DirectoryName $newFileName
        
        if ($pdf.FullName -eq $newFilePath) {
            Write-Host "  OK: Already has correct name" -ForegroundColor Green
            $skippedCount++
        }
        elseif (Test-Path $newFilePath) {
            Write-Host "  WARNING: Target name already exists, adding suffix" -ForegroundColor Yellow
            $counter = 1
            do {
                $newBaseName = "$lastNameFirstAuthor et al., $($metadata.Year) ($counter)"
                $newBaseName = Get-ValidFileName -Name $newBaseName
                $newFileName = "$newBaseName.pdf"
                $newFilePath = Join-Path $pdf.DirectoryName $newFileName
                $counter++
            } while (Test-Path $newFilePath)
            
            if ($WhatIf) {
                Write-Host "  --> Would rename to: $newFileName" -ForegroundColor Cyan
                $successCount++
            } else {
                Rename-Item -Path $pdf.FullName -NewName $newFileName -ErrorAction Stop
                Write-Host "  OK: Renamed to: $newFileName" -ForegroundColor Green
                $successCount++
            }
        }
        else {
            if ($WhatIf) {
                Write-Host "  --> Would rename to: $newFileName" -ForegroundColor Cyan
                $successCount++
            } else {
                Rename-Item -Path $pdf.FullName -NewName $newFileName -ErrorAction Stop
                Write-Host "  OK: Renamed to: $newFileName" -ForegroundColor Green
                $successCount++
            }
        }
    }
    catch {
        Write-Host "  ERROR: $($_.Exception.Message)" -ForegroundColor Red
        $failedCount++
    }
    
    Write-Host ""
}

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Summary:" -ForegroundColor Cyan
Write-Host "  Total files: $($pdfFiles.Count)"
Write-Host "  Successfully renamed: $successCount" -ForegroundColor Green
Write-Host "  Skipped: $skippedCount" -ForegroundColor Yellow
Write-Host "  Failed: $failedCount" -ForegroundColor Red
if ($WhatIf) {
    Write-Host ""
    Write-Host "NOTE: This was a dry run. Use without -WhatIf to actually rename files." -ForegroundColor Magenta
}
