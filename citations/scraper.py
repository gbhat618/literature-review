import os
import json
import time
import random
from playwright.sync_api import sync_playwright
from config import PROGRESS_DIR

class Scraper:
    def __init__(self, input_file):
        self.input_file = input_file
        self.progress_file = self._get_progress_file_path()
        self.data = self._load_data()

    def _get_progress_file_path(self):
        if not os.path.exists(PROGRESS_DIR):
            os.makedirs(PROGRESS_DIR)
        filename = os.path.basename(self.input_file)
        return os.path.join(PROGRESS_DIR, f"{filename}.json")

    def _load_data(self):
        if os.path.exists(self.progress_file):
            with open(self.progress_file, 'r') as f:
                return json.load(f)
        else:
            with open(self.input_file, 'r') as f:
                queries = [line.strip() for line in f.readlines()]
                return [{"query": query, "status": "pending", "citation": None} for query in queries]

    def _save_progress(self):
        with open(self.progress_file, 'w') as f:
            json.dump(self.data, f, indent=4)

    def scrape(self):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            page = browser.new_page()

            for item in self.data:
                if item["status"] == "completed":
                    continue

                query = item["query"]
                query = query.replace(",", " , ")
                print(f"Scraping: {query}")

                try:
                    page.goto("https://scholar.google.com")
                    page.fill('input[name="q"]', query)
                    page.click('button[type="submit"]')
                    page.wait_for_load_state('networkidle')

                    page.click('.gs_or_cit', timeout=5000)
                    page.wait_for_selector('#gs_citt', state='visible')
                    
                    harvard_citation = page.locator("tr:has-text('Harvard') .gs_citr").inner_text()
                    
                    item["citation"] = harvard_citation
                    item["status"] = "completed"
                    print(f"  -> Success: {harvard_citation[:30]}...")

                except Exception as e:
                    item["status"] = "failed"
                    print(f"  -> Failed: {e}")
                
                self._save_progress()
                
                sleep_time = random.uniform(5, 15)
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

        citations = [item['citation'] for item in self.data if item.get('status') == 'completed' and item.get('citation')]
        citations = sorted(citations)
        
        if not citations:
            print("No completed citations found to generate the file.")
            return

        base_filename = os.path.splitext(os.path.basename(self.input_file))[0]
        output_filename = f"{base_filename}_citations.txt"
        
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write("\n\n".join(citations))
        
        print(f"Successfully generated citation file: {output_filename}")
