/**
 * Scans the first table in the Doc and exports "Title" and "Link"
 * directly to a new Google Sheet.
 */
function exportToGoogleSheet() {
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
    ui.alert('Error', 'No table found in this document.', ui.ButtonSet.OK);
    return;
  }

  // 2. Prepare Data Array (Start with Headers)
  // setValues() expects a 2D array: [[Row1Col1, Row1Col2], [Row2Col1, Row2Col2]]
  const sheetData = [['Title', 'Link']];

  // 3. Extract Data from Doc
  const numRows = table.getNumRows();
  // Start loop at 1 to skip the Doc table header
  for (let i = 1; i < numRows; i++) {
    const row = table.getRow(i);
    const contentCell = row.getCell(1); // Column 2
    const rawText = contentCell.getText();

    const extracted = extractTitleAndLink(rawText);

    // Only add if we found meaningful data
    if (extracted.title || extracted.link) {
      sheetData.push([extracted.title, extracted.link]);
    }
  }

  // 4. Create a New Spreadsheet
  const dateStr = new Date().toISOString().slice(0,10);
  const newSheet = SpreadsheetApp.create(`Extracted Papers - ${dateStr}`);
  const sheet = newSheet.getSheets()[0];

  // 5. Write Data to Sheet (Efficient Bulk Write)
  if (sheetData.length > 0) {
    // getRange(startRow, startCol, numRows, numCols)
    sheet.getRange(1, 1, sheetData.length, 2).setValues(sheetData);
    
    // Optional: Freeze header and bold it
    sheet.setFrozenRows(1);
    sheet.getRange(1, 1, 1, 2).setFontWeight("bold");
    sheet.autoResizeColumns(1, 2);
  }

  // 6. Show Success Message with Link
  const url = newSheet.getUrl();
  const htmlOutput = HtmlService.createHtmlOutput(
    `<p>Export complete!</p><p><a href="${url}" target="_blank">Click here to open your new Sheet</a></p>`
  ).setWidth(350).setHeight(100);
  
  ui.showModalDialog(htmlOutput, 'Export Successful');
}

/**
 * Helper: Extracts Title and Link from cell text
 */
function extractTitleAndLink(text) {
  // Split by newlines or soft returns to handle different formatting
  const lines = text.split(/[\r\n]+/);
  
  let title = "";
  let link = "";

  for (let line of lines) {
    line = line.trim();
    
    // Check for Title
    if (line.startsWith("Title:")) {
      title = line.substring(6).trim();
    }
    
    // Check for Link (looks for "Link:" or http)
    else if (line.startsWith("Link:")) {
      link = line.substring(5).trim();
    } 
    else if (line.startsWith("http")) {
      link = line;
    }
  }

  return { title: title, link: link };
}