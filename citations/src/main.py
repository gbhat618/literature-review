import argparse
try:
    from src.scraper import Scraper
except ImportError:
    from scraper import Scraper

def main():
    parser = argparse.ArgumentParser(description="Scrape Google Scholar for citations.")
    parser.add_argument("--name", required=True, help="Name of the session/output (e.g., chapter-1)")
    parser.add_argument("--input-file", help="Path to the input CSV file (without headers: paper name, author)")
    parser.add_argument("--task", required=True, choices=["scrape", "summary", "generate"], help="Task to perform")
    parser.add_argument("--resume", action="store_true", help="Resume scraping (only for --task scrape)")

    args = parser.parse_args()

    if args.resume and args.task != "scrape":
        parser.error("--resume can only be used with --task scrape")

    if args.task == "scrape" and not args.input_file:
         parser.error("--input-file is required for scrape task")

    scraper = Scraper(name=args.name, input_file=args.input_file)

    if args.task == "scrape":
        scraper.scrape(resume=args.resume)
    elif args.task == "summary":
        scraper.summary()
    elif args.task == "generate":
        scraper.generate_citations_file()

if __name__ == "__main__":
    main()
