import httpx
from parsel import Selector
import re

async def main() -> list[dict[str, str]]:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": "https://mzh.moegirl.org.cn/",
        "Connection": "keep-alive",
    }
    
    url = "https://mzh.moegirl.org.cn/%E4%B8%96%E7%95%8C%E8%AE%A1%E5%88%92_%E5%BD%A9%E8%89%B2%E8%88%9E%E5%8F%B0_feat._%E5%88%9D%E9%9F%B3%E6%9C%AA%E6%9D%A5/%E5%8E%86%E5%8F%B2%E6%B4%BB%E5%8A%A8"
    
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        response = await client.get(url)
        sel = Selector(text=response.text)

    res: list[dict[str, str]] = []

    # Array.from(document.querySelectorAll('tr>th[colspan="4"]>b')).map(e => e.innerText)
    # 提取/.+、(?P<translate>[^\/])\/(?P<original>)/
    # 去除original中（）及其包含内容
    #
    # Array.from(document.querySelectorAll(`tr:has(>th[colspan="4"])+tr>td:nth-child(3) a`)).map(e => e.href)
    # 提取url
    #
    # 最后结构
    # [
    #     {
    #         "translate": "xxx",
    #         "original": "xxx",
    #         "url": "xxx"
    #     },
    #     ...
    # ]

    # 使用 XPath 找到所有包含标题的 tr
    # 逻辑：查找包含具有 colspan="4" 的 th，且 th 下有 b 标签的 tr
    rows = sel.xpath('//tr[th[@colspan="4" and b]]')

    for row in rows:
        # 1. 提取标题文本
        # 注意：萌百的结构中 b 标签内可能嵌套 a 标签或其他节点，使用 string(.) 获取所有文本
        raw_title = row.xpath('string(./th[@colspan="4"]/b)').get("").strip()
        
        # 修正正则：匹配 "/编号、译名/原名" 格式
        # 示例 raw_title: "/1、雨落于不曾改变的今日 / 雨上がりの先の夜空に"
        # 这里的正则根据你的需求做了适配
        match = re.search(r"^.+?、\s*(.*?)\s*/\s*(.*)$", raw_title)
        
        if match:
            translate = match.group(1).strip()
            # 去除原名中的括号内容（包含全角和半角）
            original_raw = match.group(2).strip()
            original = re.sub(r"（.*?）|\(.*?\)", "", original_raw).strip()

            # 2. 获取紧随其后的 tr 里的第 3 个 td
            # ./following-sibling::tr[1] 表示同级的下一个 tr
            event_url = row.xpath('./following-sibling::tr[1]/td[3]//a/@href').get("")

            if translate and original:
                res.append({
                    "translate": translate,
                    "original": original,
                    "url": str(response.url.join(event_url)) if event_url else "",
                })

    return res

if __name__ == "__main__":
    import asyncio
    import json

    result = asyncio.run(main())
    print(json.dumps(result, ensure_ascii=False, indent=2))
