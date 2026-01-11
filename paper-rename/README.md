# PDF Renaming Solution using PowerShell

## Overview
This solution renames research papers in the format: **"<First author last name> et al., <publication year>.pdf"**

Windows File Explorer uses **embedded PDF metadata** for fast searching, not file content scanning. This metadata includes:
- Author names
- Title
- Creation/Modification dates  
- Keywords
- Subject

## Solution Approach

I've created **two PowerShell scripts** for you:

### 1. `Rename-PDFs.ps1` (Basic - Uses Windows Shell COM)
- Uses `Shell.Application` COM object to read Windows-indexed metadata
- **Pros**: Simple, uses Windows built-in functionality
- **Cons**: Only works if Windows has indexed the PDF metadata
- May not work for all PDFs

### 2. `Rename-PDFs-Advanced.ps1` (Recommended)
- Reads PDF metadata directly from the binary PDF structure
- **Pros**: Works with most PDFs regardless of Windows indexing
- **Cons**: Slightly slower
- **Best choice** for your use case

## Usage

### Basic Usage (Current folder only):
```powershell
cd "C:\Users\bhatg\Desktop\lit-review\old-laptop\lit-review\papers"
.\Rename-PDFs-Advanced.ps1 -WhatIf
```

### Preview Changes (Dry Run):
```powershell
# Preview what would be renamed without actually renaming
.\Rename-PDFs-Advanced.ps1 -WhatIf
```

### Show Metadata:
```powershell
# Show extracted author, title, and year for each PDF
.\Rename-PDFs-Advanced.ps1 -WhatIf -ShowMetadata
```

### Actually Rename Files:
```powershell
# Remove -WhatIf to perform actual renaming
.\Rename-PDFs-Advanced.ps1
```

### Include Subfolders:
```powershell
# Process all PDFs in subdirectories too
.\Rename-PDFs-Advanced.ps1 -Recursive
```

### Specify Different Folder:
```powershell
# Process PDFs in a specific folder
.\Rename-PDFs-Advanced.ps1 -FolderPath ".\new-downloads" -WhatIf
```

## How it Works

1. **Metadata Extraction**: The script reads PDF binary data and extracts:
   - `/Author` field for author names
   - `/CreationDate` or `/ModDate` for publication year
   - `/Title` field (for reference/debugging)

2. **Author Parsing**: Handles different author name formats:
   - "LastName, FirstName"  → Extracts "LastName"
   - "FirstName LastName"   → Extracts "LastName"
   - Multiple authors separated by `;` or `|`

3. **Filename Generation**: Creates filename as:
   - `"<First author last name> et al., <Year>.pdf"`
   - Example: `Reis et al., 2024.pdf`

4. **Duplicate Handling**: If target filename exists, adds `(1)`, `(2)`, etc.

5. **Error Handling**: Skips files if:
   - Cannot extract author name
   - Cannot extract year
   - Other errors occur

## Test Results

Tested on your `springer` subfolder (4 PDFs):
- ✅ Successfully processed: 3 files
- ⚠️ Skipped: 1 file (no author metadata)

Example outputs:
- `s00203-024-03911-x.pdf` → `Reis et al., 2024.pdf`
- `s00203-024-04132-y.pdf` → `Nischitha et al., 2024.pdf`
- `s13205-023-03605-z.pdf` → `Toppo et al., 2023.pdf`

## Recommendations

### Step-by-Step Process:

1. **First, do a dry run to preview**:
   ```powershell
   cd "C:\Users\bhatg\Desktop\lit-review\old-laptop\lit-review\papers"
   .\Rename-PDFs-Advanced.ps1 -WhatIf -ShowMetadata
   ```

2. **Review the output** - check for:
   - Files that will be skipped (missing metadata)
   - Duplicate filenames
   - Incorrect author/year extraction

3. **Run on a small subset first**:
   ```powershell
   # Test on springer folder
   cd springer
   ..\Rename-PDFs-Advanced.ps1
   cd ..
   ```

4. **Then run on main folder**:
   ```powershell
   .\Rename-PDFs-Advanced.ps1
   ```

5. **Finally, process subfolders**:
   ```powershell
   .\Rename-PDFs-Advanced.ps1 -Recursive
   ```

## Handling PDFs Without Metadata

For PDFs that don't have embedded metadata:
- The script will skip them and report "Could not extract author name" or "Could not extract publication year"
- You'll need to manually rename these or add metadata using Adobe Acrobat or similar tools
- Alternatively, use the filename or do a manual search to add metadata

## Alternative: Manual Metadata Addition

If many files are missing metadata:
1. Use **Adobe Acrobat DC** or **PDFtk** to add author/date metadata
2. Then run the script again

## Backup Recommendation

**Before running without -WhatIf**, consider:
```powershell
# Create a backup
Copy-Item -Path "C:\Users\bhatg\Desktop\lit-review\old-laptop\lit-review\papers" -Destination "C:\Users\bhatg\Desktop\lit-review\papers-backup" -Recurse
```

## Troubleshooting

### Issue: "Could not extract author name"
- PDF doesn't have `/Author` metadata embedded
- Solution: Add metadata manually or skip the file

### Issue: "Could not extract publication year"
- PDF doesn't have `/CreationDate` or `/ModDate` in metadata
- Solution: Extract year from filename if present, or add metadata

### Issue: Target name already exists
- Two PDFs have same author and year
- Script automatically adds (1), (2), etc. suffix

## Script Parameters Summary

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `-FolderPath` | String | "." | Folder to process |
| `-WhatIf` | Switch | False | Preview changes only |
| `-Recursive` | Switch | False | Include subfolders |
| `-ShowMetadata` | Switch | False | Display extracted metadata |

## Next Steps

1. **Test the script** in dry-run mode first
2. **Backup your files** if needed
3. **Run the script** on one folder at a time
4. **Check results** and iterate
5. For files that fail, consider adding metadata or manual renaming

---

**Note**: The script uses .NET libraries already available in PowerShell, so no additional installations are required!
