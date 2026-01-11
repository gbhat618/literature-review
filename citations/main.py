import argparse
from scraper import Scraper

def main():
    parser = argparse.ArgumentParser(description="Scrape Google Scholar for citations.")
    parser.add_argument("input_file", help="Path to the input CSV file (e.g., @/chapter1_list.csv)")
    parser.add_argument("--scrape", action="store_true", help="Start scraping.")
    parser.add_argument("--resume", action="store_true", help="Resume scraping from the last session.")
    parser.add_argument("--summary", action="store_true", help="Show a summary of the scraping progress.")
    parser.add_argument("--generate", action="store_true", help="Generate a text file with the list of citations.")

    args = parser.parse_args()

    input_file = args.input_file
    if input_file.startswith('@'):
        input_file = input_file[1:]

    scraper = Scraper(input_file)

    if args.scrape or args.resume:
        scraper.scrape()
    elif args.summary:
        scraper.summary()
    elif args.generate:
        scraper.generate_citations_file()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
