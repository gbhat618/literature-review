import os
import re
import csv
import glob

def extract_info_from_reviews(directory):
    # Find all pattern files, typically 'Chapter * - List of All Literature Reviews.txt'
    # but we can just look for .txt files and maybe filter if needed.
    # The user mentioned "Chapter * - List of All Literature Reviews.txt"
    files = glob.glob(os.path.join(directory, "Chapter * - List of All Literature Reviews.txt"))
    
    if not files:
        print(f"No matching files found in {directory}")
        return

    print(f"Found {len(files)} files to process.")

    for file_path in sorted(files):
        print(f"Processing: {file_path}")
        process_single_file(file_path)

def process_single_file(file_path):
    # User wants "chapter-x.csv". Extract number.
    basename = os.path.basename(file_path)
    match = re.search(r'Chapter (\d+)', basename, re.IGNORECASE)
    if match:
        chapter_num = match.group(1)
        output_csv_name = f"chapter-{chapter_num}.csv"
    else:
        # Fallback if pattern doesn't match
        output_csv_name = os.path.splitext(basename)[0] + ".csv"
        
    output_csv_path = os.path.join(os.path.dirname(file_path), output_csv_name)

    encodings_to_try = ['utf-8', 'latin-1', 'cp1252']
    content = ""
    
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue
    
    if not content:
        print(f"Failed to read {file_path} with standard encodings.")
        return

    # Split into entries. It seems entries are separated by blank lines or headers.
    # Looking at the file content, it seems consistent:
    # <Number>
    # Title: ...
    # Link: ...
    # <Review Paragraph>
    
    # We can regex for "Title:" to find start of entries.
    
    entries = []
    
    # Simple state machine or regex splitting
    # Let's simple split by lines and process
    
    lines = content.split('\n')
    
    current_title = None
    current_author = None
    
    # We collect pairs.
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        if line.startswith("Title:"):
            title = line[len("Title:"):].strip()
            # If title is empty, it might be on next line? Or just empty.
            # Assuming title is on same line for now based on sample.
            current_title = title
            
            # Look ahead for Link: and then the review text
            j = i + 1
            review_text = ""
            found_link = False
            
            while j < len(lines):
                next_line = lines[j].strip()
                if next_line.startswith("Link:"):
                    found_link = True
                    j += 1
                    continue
                
                # If we hit next Number or Title, stop. 
                # Numbers seem to be on their own line, just digits?
                if re.match(r'^\d+$', next_line):
                    # Next entry starter
                    break
                if next_line.startswith("Title:"):
                    break
                    
                # If it's the review text...
                # Usually after Link there might be blank lines
                if found_link and next_line:
                    # heuristic: This is likely the review citation line if it starts with a Name
                    # or contains the citation.
                    # We accumulate all lines until next entry just in case, but usually the first paragraph has the author info.
                    review_text += next_line + " "
                
                j += 1
            
            # Now extract author from review_text
            author = extract_author(review_text)
            if current_title: # Only add if we have a title (some might be empty?)
                 entries.append((current_title, author))
            
            # Jump i to j-1 because the loop increments i
            i = j - 1
            
        i += 1
        
    # Write to CSV
    with open(output_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        # User requested: papername, author (without headers)
        for title, author in entries:
            writer.writerow([title, author])
            
    print(f"  -> Wrote {len(entries)} entries to {output_csv_name}")

def extract_author(text):
    text = text.strip()
    if not text:
        return "Unknown"
        
    # Pattern 1: Start of sentence: "Name et al. (Year)" or "Name and Name (Year)" or "Name (Year)"
    # Clean up leading non-alpha if any?
    
    # Regex for "Name et al." at start
    # We want just the First Author.
    
    # Heuristic A: "Author et al." at start
    match = re.search(r'^([A-Z][a-zA-Z\-]*) (et al\.|and)', text)
    if match:
        return match.group(1)

    # Heuristic B: "Author (Year)" at start
    match = re.search(r'^([A-Z][a-zA-Z\-]*) \(\d{4}\)', text)
    if match:
        return match.group(1)
        
    # Heuristic C: Parenthetical at end of sentence or paragraph: "(Author et al., Year)" or "(Author, Year)"
    # We look for the pattern (Name et al., Year) or (Name, Year)
    # This is a bit looser.
    
    # Find all parenthetical citations
    citations = re.findall(r'\(([A-Z][a-zA-Z\-]*) (?:et al\.|and)?.*?, \d{4}.*?\)', text)
    if citations:
        # Return the first captured group of the first match? or last?
        # Usually checking the sample: "... (Amirita et al., 2012[d])." -> Amirita
        # "... (Kedar et al., 2014)." -> Kedar
        return citations[0] # Return the name part
        
    # Fallback: Check if text starts with "The existence ..." and maybe the citation is later.
    # If we failed to match start, we rely on the parenthetical search above.
    
    return "Unknown"

def process_additional_entries(directory, file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        print("Failed to read additional_entries.txt with utf-8.")
        return

    current_chapter = None
    entries_per_chapter = {} # { "Chapter 1": [ (title, author), ... ] }
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # Detect Chapter header
        # "Chapter 1"
        # "======================"
        if line.lower().startswith("chapter"):
            # Extract chapter number or full name
            # Assuming format "Chapter <N>"
            # We want to map this to the filename "Chapter <N> - List of All Literature Reviews.csv"
            # Let's just store "Chapter <N>" part.
            current_chapter = line # e.g. "Chapter 1"
            if current_chapter not in entries_per_chapter:
                entries_per_chapter[current_chapter] = []
            i += 1
            # Skip separator line if present
            if i < len(lines) and lines[i].strip().startswith("=="):
                i += 1
            continue
            
        if line.startswith("Title:"):
            if not current_chapter:
                print(f"Warning: Entry found before any chapter header at line {i+1}")
                i += 1
                continue
                
            title = line[len("Title:"):].strip()
            
            # Look ahead for Author:
            author = "Unknown"
            j = i + 1
            while j < len(lines):
                next_line = lines[j].strip()
                if next_line.startswith("Author:"):
                    author = next_line[len("Author:"):].strip()
                    break
                if next_line.startswith("Title:") or next_line.lower().startswith("chapter"):
                    # Start of next entry or chapter
                    break
                if next_line == "":
                    # Blank line, keep looking
                    j += 1
                    continue
                # If random text, ignore? User file seems structured.
                j += 1
            
            entries_per_chapter[current_chapter].append((title, author))
            # Advance main loop to j (will be incremented)
            # Actually if we found author at j, we are good.
            # If we didn't find author, we still consumed lines potentially? 
            # No, simple parsing: just look for Title and Author in current block.
            # Let's just increment i.
            
        i += 1

    # Now append to CSVs
    for chapter_name, entries in entries_per_chapter.items():
        # Find the matching CSV file
        # Heuristic: "Chapter 1" -> "chapter-1.csv"
        match = re.search(r'Chapter (\d+)', chapter_name, re.IGNORECASE)
        if match:
            chapter_num = match.group(1)
            target_filename = f"chapter-{chapter_num}.csv"
        else:
            print(f"Warning: Could not parse chapter number from {chapter_name}")
            continue
            
        target_csv_path = os.path.join(directory, target_filename)
        
        if not os.path.exists(target_csv_path):
            print(f"Warning: Target CSV {target_filename} does not exist. Creating it.")
            
        print(f"Appending {len(entries)} entries to {target_filename}")
        
        with open(target_csv_path, 'a', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            for title, author in entries:
                writer.writerow([title, author])

if __name__ == "__main__":
    # Assuming script is run from project root or checks current dir
    # we want to target citations/reviews relative to where this script is, or absolute path.
    # If this script is in citations/, then reviews is ./reviews
    
    # Fix for path relative to script location
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # If script is in citations/
    reviews_dir = os.path.join(script_dir, "reviews")
    
    if not os.path.exists(reviews_dir):
        # Maybe script is IN reviews dir (if I put it there as per plan check)
        # I am writing to citations/extract_titles.py, so reviews is ./reviews
        pass
    else:
        # If script is in citations/, target is citations/reviews
        pass
        
    # Actually, check where I am putting this.
    # Plan said: citations/extract_titles.py
    # So reviews dir is citations/reviews
    
    target_dir = os.path.join(script_dir, "reviews")
    extract_info_from_reviews(target_dir)

    # Process additional entries
    additional_entries_path = os.path.join(target_dir, "additional_entries.txt")
    if os.path.exists(additional_entries_path):
        print(f"Found additional entries file: {additional_entries_path}")
        process_additional_entries(target_dir, additional_entries_path)
    else:
        print(f"Additional entries file not found at {additional_entries_path}")


