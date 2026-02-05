import unittest
import os
import shutil
import json
import sys

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.scraper import Scraper
try:
    from src.config import PROGRESS_DIR
except ImportError:
    from config import PROGRESS_DIR

class TestScraperResume(unittest.TestCase):
    def setUp(self):
        self.test_name = "test_resume"
        self.test_input_file = os.path.join(os.path.dirname(__file__), 'test_resume_input.csv')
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

    def test_resume_merges_new_data(self):
        print("Testing Resume Data Merge...")
        
        # 1. Create initial input
        with open(self.test_input_file, "w") as f:
            f.write("Paper A, Author A\n")
            
        # 2. Simulate initial scrape (create progress file manually)
        initial_data = [{"query": "Paper A, Author A", "status": "completed", "citation": "Citation A"}]
        if not os.path.exists(PROGRESS_DIR):
            os.makedirs(PROGRESS_DIR)
        with open(self.progress_file, "w") as f:
            json.dump(initial_data, f)
            
        # 3. Append new data to input
        with open(self.test_input_file, "a") as f:
            f.write("Paper B, Author B\n")
            
        # 4. Initialize scraper
        scraper = Scraper(name=self.test_name, input_file=self.test_input_file)
        
        # 5. Verify merging
        self.assertEqual(len(scraper.data), 2, "Should have 2 items (1 existing + 1 new)")
        self.assertEqual(scraper.data[0]['query'], "Paper A, Author A")
        self.assertEqual(scraper.data[0]['status'], "completed")
        self.assertEqual(scraper.data[1]['query'], "Paper B, Author B")
        self.assertEqual(scraper.data[1]['status'], "pending")
        
        print("Resume merge test passed!")

if __name__ == '__main__':
    unittest.main()
