import os
import json
import time
import random

try:
    from src.config import PROGRESS_DIR
except ImportError:
    from config import PROGRESS_DIR

class Scraper:
    def __init__(self, name, input_file=None):
        self.name = name
        self.input_file = input_file
        self.progress_file = self._get_progress_file_path()
        self.data = self._load_data()

    def _get_progress_file_path(self):
        if not os.path.exists(PROGRESS_DIR):
            os.makedirs(PROGRESS_DIR)
        return os.path.join(PROGRESS_DIR, f"{self.name}.json")

    def _load_data(self):
        # Load existing progress
        loaded_data = []
        if os.path.exists(self.progress_file):
            with open(self.progress_file, 'r') as f:
                loaded_data = json.load(f)

        if not self.input_file:
             return loaded_data
        
        # Load and merge input file
        if os.path.exists(self.input_file):
            with open(self.input_file, 'r') as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]
            
            existing_queries = {item['query'] for item in loaded_data}
            
            for line in lines:
                parts = line.split(',')
                if len(parts) >= 2:
                    paper = ",".join(parts[:-1]).strip()
                    author = parts[-1].strip()
                    query = f"{paper}, {author}"
                else:
                    query = line
                
                if query not in existing_queries:
                    loaded_data.append({"query": query, "status": "pending", "citation": None})
                    existing_queries.add(query)

        return loaded_data

    def _save_progress(self):
        with open(self.progress_file, 'w') as f:
            json.dump(self.data, f, indent=4)

    def scrape(self, resume=False):
        if not self.data:
            print("No data to scrape.")
            return

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()

            for item in self.data:
                if resume and item["status"] == "completed":
                    continue

                query = item["query"]
                print(f"Scraping: {query}")

                try:
                    page.goto("https://scholar.google.com")
                    page.fill('input[name="q"]', query)
                    
                    # Click search and handle potential navigation
                    with page.expect_navigation(wait_until="networkidle"):
                        page.click('button[type="submit"]')

                    # Check for CAPTCHA/unusual traffic
                    if "unusual traffic" in page.content() or "CAPTCHA" in page.content() or "recaptcha" in page.content():
                        print("CAPTCHA detected! Please solve it in the browser window.")
                        print("Press Enter here in the terminal once you have solved it and results are visible...")
                        input()
                    
                    # Wait for results or citation link
                    try:
                        page.wait_for_selector('.gs_or_cit', state='visible', timeout=10000)
                    except:
                        # Double check if it's just no results or captcha reappeared
                        if "unusual traffic" in page.content():
                            print("CAPTCHA detected again! Please solve it.")
                            input()
                            page.wait_for_selector('.gs_or_cit', state='visible', timeout=10000)
                        else:
                            raise Exception("Citation button not found (Timeout)")

                    page.click('.gs_or_cit')
                    
                    try:
                        page.wait_for_selector('#gs_citt', state='visible', timeout=10000)
                    except:
                         raise Exception("Citation modal not found (Timeout)")
                    
                    try:
                        harvard_citation = page.locator("tr:has-text('Harvard') .gs_citr").inner_text()
                    except:
                         raise Exception("Harvard citation not found in modal")
                    
                    if not harvard_citation:
                         raise Exception("Extracted citation is empty")

                    item["citation"] = harvard_citation
                    item["status"] = "completed"
                    print(f"  -> Success: {harvard_citation[:30]}...")

                except Exception as e:
                    item["status"] = "failed"
                    print(f"  -> Failed: {e}")
                
                self._save_progress()
                
                sleep_time = random.uniform(5, 10)
                print(f"Sleeping for {sleep_time:.2f} seconds...")
                time.sleep(sleep_time)

            browser.close()

    def summary(self):
        completed = sum(1 for item in self.data if item["status"] == "completed")
        pending = sum(1 for item in self.data if item["status"] == "pending")
        failed = sum(1 for item in self.data if item["status"] == "failed")
        total = len(self.data)
        
        print("Progress Summary:")
        print(f"  - Total: {total}")
        print(f"  - Completed: {completed}")
        print(f"  - Pending: {pending}")
        print(f"  - Failed: {failed}")

    def generate_citations_file(self):
        if not self.data:
            print("No data found. Run a scrape first.")
            return

        completed_items = [item for item in self.data if item.get('status') == 'completed' and item.get('citation')]
        failed_items = [item for item in self.data if item.get('status') == 'failed']
        
        total = len(self.data)
        success_count = len(completed_items)
        failed_count = len(failed_items)
        
        citations = sorted([item['citation'] for item in completed_items], key=lambda x: x.casefold())

        base_filename = f"{self.name}"
        output_filename = os.path.join(PROGRESS_DIR, f"{base_filename}-citations.txt")
        
        with open(output_filename, 'w', encoding='utf-8') as f:
            # Summary Section
            f.write("Summary\n")
            f.write("---------------\n")
            f.write(f"Total entries: {total}\n")
            f.write(f"Successfully processed: {success_count}\n")
            f.write(f"Failed: {failed_count}\n")
            f.write("\n")
            
            # Failed Section
            f.write("Failed\n")
            f.write("---------------\n")
            if failed_items:
                for item in failed_items:
                    # Try to get paper and author from query if possible, otherwise just print query
                    # The query format in _load_data is "paper, author"
                    f.write(f"{item['query']}\n")
            else:
                f.write("None\n")
            f.write("\n")
            
            # Citations Section
            f.write("Citations\n")
            f.write("-------------------\n")
            if citations:
                f.write("\n\n".join(citations))
            else:
                f.write("No citations available.")
            f.write("\n")
        
        print(f"Successfully generated citation file: {output_filename}")
