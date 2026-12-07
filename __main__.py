import argparse
import json
import sys
from . import verify_citations

def main():
    parser = argparse.ArgumentParser(description="Check cited excerpt presence (not truth).")
    parser.add_argument("input", nargs="?", help="JSON file with citations array; stdin if omitted")
    args = parser.parse_args()
    try:
        data = json.load(open(args.input, encoding="utf-8")) if args.input else json.load(sys.stdin)
        citations = data.get("citations", data) if isinstance(data, dict) else data
        print(json.dumps(verify_citations(citations), ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr); return 2
    return 0
if __name__ == "__main__": raise SystemExit(main())
