from __future__ import annotations

import argparse
import json


DISABLED_MESSAGE = (
    "历史成交/历史交易参考功能已暂停。当前项目不再打开本机浏览器、"
    "不读取登录态，也不请求历史成交接口。后续重新评估后再恢复。"
)


def main() -> int:
    parser = argparse.ArgumentParser(description="历史成交功能已暂停")
    parser.add_argument("url", nargs="?", help="已停用：藏宝阁公开商品链接")
    parser.add_argument("--profile-dir", help="已停用：本机浏览器会话目录")
    parser.add_argument("--output", help="已停用：输出文件")
    parser.parse_args()

    print(
        json.dumps(
            {
                "status": "disabled",
                "error": DISABLED_MESSAGE,
                "doc": "docs/TRADE_HISTORY_LOGIN.md",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
