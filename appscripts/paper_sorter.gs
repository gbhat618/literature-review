/**
 * 1. Primary Sort: Chronological (2000-2025).
 * 2. Secondary Sort: Alphabetical by Author (Longest Paragraph).
 * 3. Fix: Handles Soft Returns (Shift+Enter) so it doesn't accidentally delete paragraphs with links.
 */
function sortTableFinal() {
  const doc = DocumentApp.getActiveDocument();
  const body = doc.getBody();
  const ui = DocumentApp.getUi();

  // 1. Find the table
  let table = null;
  for (let i = 0; i < body.getNumChildren(); i++) {
    const child = body.getChild(i);
    if (child.getType() === DocumentApp.ElementType.TABLE) {
      table = child.asTable();
      break;
    }
  }

  if (!table) {
    ui.alert('Error', 'No table found.', ui.ButtonSet.OK);
    return;
  }

  // 2. Extract Data
  const rowsData = [];
  const startRowIndex = 1; 
  const numRows = table.getNumRows();

  for (let i = startRowIndex; i < numRows; i++) {
    const row = table.getRow(i);
    const contentCell = row.getCell(1); 
    const rawText = contentCell.getText();
    
    // Extract Year (Now safer against soft returns)
    const year = extractYearSmart(rawText);
    
    // Extract Author Paragraph (Longest text block)
    const sortText = extractLongestParagraph(rawText);

    rowsData.push({
      year: year,
      sortText: sortText,
      rowCopy: row.copy() 
    });
  }

  // 3. Sort
  rowsData.sort((a, b) => {
    // Level 1: Year (Ascending)
    if (a.year !== b.year) {
      return a.year - b.year; 
    }
    // Level 2: Alphabetical
    return a.sortText.localeCompare(b.sortText);
  });

  // 4. Renumber (1 to N)
  rowsData.forEach((item, index) => {
    const snCell = item.rowCopy.getCell(0);
    snCell.setText((index + 1).toString());
  });

  // 5. Rebuild Table
  for (let i = numRows - 1; i >= startRowIndex; i--) {
    table.removeRow(i);
  }

  for (const item of rowsData) {
    table.appendTableRow(item.rowCopy);
  }

  ui.alert('Success', 'Table sorted. Missed years fixed.', ui.ButtonSet.OK);
}

/**
 * Extracts year with high precision.
 */
function extractYearSmart(text) {
  // STRATEGY 1: Strict Citation Search (High Confidence)
  // We search the RAW text first. 
  // The pattern (20xx) is very rare in URLs, so this is safe and fixes the "deleted line" bug.
  const parenRegex = /\((20\d{2})\)/g;
  let match;
  while ((match = parenRegex.exec(text)) !== null) {
    const y = parseInt(match[1], 10);
    if (y >= 2000 && y <= 2025) return y; 
  }

  // STRATEGY 2: Fallback to plain year (Low Confidence)
  // Only now do we clean the text to avoid picking up numbers from URLs.
  // We split by \r AND \n to handle Soft Returns.
  const lines = text.split(/[\r\n]+/);
  
  const cleanLines = lines.filter(line => {
    const t = line.trim().toLowerCase();
    return !t.startsWith("link") && !t.includes("http") && !t.includes("doi.org");
  });
  const cleanText = cleanLines.join(' ');

  const plainRegex = /\b(20\d{2})\b/g;
  while ((match = plainRegex.exec(cleanText)) !== null) {
    const y = parseInt(match[1], 10);
    if (y >= 2000 && y <= 2025) return y;
  }

  return 9999;
}

/**
 * Extract longest paragraph (Author text), handling soft returns.
 */
function extractLongestParagraph(text) {
  // Split by Newline OR Carriage Return to separate Link from Text
  const lines = text.split(/[\r\n]+/);
  let longestLine = "";
  
  for (const line of lines) {
    if (line.includes("http")) continue;
    
    const clean = line.trim();
    if (clean.length > longestLine.length) {
      longestLine = clean;
    }
  }
  
  return longestLine.toLowerCase();
}