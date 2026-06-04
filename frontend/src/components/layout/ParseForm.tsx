import { Search, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Button } from "../ui/Button";

export function ParseForm({ loading, onSubmit }: { loading: boolean; onSubmit: (url: string) => void }) {
  const [url, setUrl] = useState("");

  return (
    <form
      className="parse-form"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(url.trim());
      }}
    >
      <label htmlFor="listing-url">藏宝阁公开商品链接</label>
      <div className="parse-row">
        <input
          id="listing-url"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          placeholder="https://yys.cbg.163.com/cgi/mweb/equip/..."
        />
        <Button disabled={loading || !url.trim()} loading={loading} type="submit">
          <Search className="h-4 w-4" />
          {loading ? "正在读取..." : "生成账号报告"}
        </Button>
      </div>
      <p className="mt-3 inline-flex items-center gap-2">
        <ShieldCheck className="h-4 w-4 text-emerald-600" />
        只读取当前公开商品数据；本工具不接收账号、密码、验证码或 Cookie。
      </p>
    </form>
  );
}
