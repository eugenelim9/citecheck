import argparse
import json
import sys
from . import verify_citations

def main():
    parser = argparse.ArgumentParser(description="Check cited excerpt presence (not truth).")
    parser.add_argument("input", nargs="?", help="JSON file with citations array; stdin if omitted")
    args = parser.parse_args()
    try:
        if args.input:
            with open(args.input, encoding="utf-8") as source:
                data = json.load(source)
        else:
            data = json.load(sys.stdin)
        citations = data.get("citations") if isinstance(data, dict) else data
        if not isinstance(citations, list):
            raise ValueError("Expected a citations array, or an object with a citations array.")
        for index, citation in enumerate(citations, start=1):
            if not isinstance(citation, dict):
                raise ValueError(f"Citation {index} must be an object.")
        print(json.dumps(verify_citations(citations), ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr); return 2
    return 0
if __name__ == "__main__": raise SystemExit(main())
