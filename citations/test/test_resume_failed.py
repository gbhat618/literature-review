import unittest
import os
import json
import sys
from unittest.mock import MagicMock, patch

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.scraper import Scraper
try:
    from src.config import PROGRESS_DIR
except ImportError:
    from config import PROGRESS_DIR

class TestResumeFailed(unittest.TestCase):
    def setUp(self):
        self.test_name = "test_resume_failed"
        self.test_input_file = os.path.join(os.path.dirname(__file__), 'test_resume_failed_input.csv')
        self.progress_file = os.path.join(PROGRESS_DIR, f"{self.test_name}.json")
        
        # Cleanup
        if os.path.exists(self.progress_file):
            os.remove(self.progress_file)
        if os.path.exists(self.test_input_file):
            os.remove(self.test_input_file)

    def tearDown(self):
        if os.path.exists(self.progress_file):
            os.remove(self.progress_file)
        if os.path.exists(self.test_input_file):
            os.remove(self.test_input_file)

    def test_resume_retries_failed(self):
        print("Testing Resume Retries Failed Items...")
        
        # 1. Create input file
        with open(self.test_input_file, "w") as f:
            f.write("Paper Failed, Author F\n")
            f.write("Paper New, Author N\n")
            
        # 2. Create initial progress with one failed item
        initial_data = [
            {"query": "Paper Failed, Author F", "status": "failed", "citation": None}
        ]
        if not os.path.exists(PROGRESS_DIR):
            os.makedirs(PROGRESS_DIR)
        with open(self.progress_file, "w") as f:
            json.dump(initial_data, f)
            
        # 3. Initialize scraper
        scraper = Scraper(name=self.test_name, input_file=self.test_input_file)
        
        # 4. Mock playwright
        mock_playwright_module = MagicMock()
        mock_sync_playwright = MagicMock()
        mock_playwright_module.sync_playwright = mock_sync_playwright
        
        # Mock browser/page
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_sync_playwright.return_value.__enter__.return_value.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value.new_page.return_value = mock_page
        
        # Mock page interactions
        mock_page.locator.return_value.inner_text.return_value = "Mock Citation"
        # Avoid input() wait on captcha check by ensuring content doesn't have it
        mock_page.content.return_value = "<html>Normal content</html>"

        # Apply patch to sys.modules to handle the local import in scrape()
        with patch.dict('sys.modules', {'playwright.sync_api': mock_playwright_module}):
            scraper.scrape(resume=True)
            
            # Check what was scraped
            queries_scraped = []
            for call in mock_page.fill.call_args_list:
                args, _ = call
                if args[0] == 'input[name="q"]':
                    queries_scraped.append(args[1])
            
            print(f"Queries scraped: {queries_scraped}")
            
            self.assertIn("Paper Failed, Author F", queries_scraped, "Failed item should be retried")
            self.assertIn("Paper New, Author N", queries_scraped, "New item should be scraped")
            self.assertEqual(len(queries_scraped), 2)

if __name__ == '__main__':
    unittest.main()
