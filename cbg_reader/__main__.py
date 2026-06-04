import argparse
import json

from .reader import CbgReader, ParseError


def main() -> int:
    parser = argparse.ArgumentParser(description="读取阴阳师藏宝阁公开商品页面")
    parser.add_argument("url", help="yys.cbg.163.com 上的公开商品链接")
    args = parser.parse_args()

    try:
        result = CbgReader().read(args.url)
    except ParseError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
