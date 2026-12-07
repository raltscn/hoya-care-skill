"""Offline HTML export from structured text and explicitly authorized local images."""
import argparse
import base64
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

MAX_IMAGE=8*1024*1024
MAX_TOTAL=16*1024*1024
CSS="""*{box-sizing:border-box}body{font-family:system-ui,'Microsoft YaHei',sans-serif;color:#263d30;background:#eef1e8;margin:0;line-height:1.65}
main{max-width:900px;margin:24px auto;background:#fffdf7;padding:32px;border-radius:16px}h1{font-size:2rem;margin:0;color:#284b38}h2{font-size:1.15rem;border-bottom:1px solid #c4d4bb;padding-bottom:6px;margin-top:24px}
.subtitle,figcaption{color:#536252;font-size:.9rem}.label{margin:18px 0;padding:12px;background:#f2f2df;border:1px solid #a0af94;max-width:320px;text-align:center;border-radius:8px}.label div:first-child{font-style:italic;font-family:Georgia,serif}
.gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}figure{margin:0}img{width:100%;height:250px;object-fit:contain;background:#eef1e8;border-radius:8px}
table{width:100%;border-collapse:collapse;margin:10px 0;font-size:.92rem}th,td{border-bottom:1px solid #d9e2d3;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#e6eddf}a{color:#315e43;overflow-wrap:anywhere}p{white-space:pre-line}footer{color:#536252;font-size:.85rem}
@media print{@page{size:A4;margin:12mm}body{background:white}main{margin:0;padding:0;max-width:none;border-radius:0}h2{break-after:avoid}tr,figure,.label{break-inside:avoid}thead{display:table-header-group}img{height:180px}}"""
CSP="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"

def text(x):
    if not isinstance(x,str):
        raise ValueError("text fields must be strings")
    return escape(x,quote=True)

def sequence(x):
    if not isinstance(x,list):
        raise ValueError("list required")
    return x

def safe_url(x):
    if not isinstance(x,str) or any(ord(c)<33 for c in x):
        raise ValueError("invalid URL")
    u=urlsplit(x)
    if u.scheme not in ("http","https") or not u.hostname or u.username or u.password:
        raise ValueError("HTTP(S) URL without credentials required")
    return text(x)

def image_html(obj,root,budget):
    if root is None or not isinstance(obj,dict):
        raise ValueError("image directory and object required")
    if obj.get("rights") not in ("user-owned","authorized","licensed"):
        raise ValueError("explicit image rights required")
    role=obj.get("role")
    if role not in ("plant","leaf","flower","species-flower"):
        raise ValueError("invalid photo role")
    rel=Path(obj["file"])
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("relative image path required")
    p=(root/rel).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("image outside approved directory or missing")
    size=p.stat().st_size
    if size>MAX_IMAGE or size>budget:
        raise ValueError("image size limit exceeded")
    data=p.read_bytes()
    if len(data)>MAX_IMAGE or len(data)>budget:
        raise ValueError("image size limit exceeded")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime="image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime="image/jpeg"
    else:
        raise ValueError("JPEG/PNG signature required")
    caption=text(obj["caption"])
    if role=="species-flower":
        caption="原种开花参考（非该园艺克隆） · "+caption
    src=obj.get("source_url","")
    if not src and obj["rights"]!="user-owned":
        raise ValueError("source URL required for third-party photo")
    link=f' · <a href="{safe_url(src)}" rel="noreferrer noopener">图片来源</a>' if src else " · 用户自有图片"
    encoded=base64.b64encode(data).decode("ascii")
    return f'<figure><img src="data:{mime};base64,{encoded}" alt="{caption}"><figcaption>{caption}{link}</figcaption></figure>',len(data)

def render(obj,image_dir=None):
    if not isinstance(obj,dict):
        raise ValueError("atlas object required")
    title=text(obj["title"])
    if not title.strip():
        raise ValueError("title required")
    labels=sequence(obj["label"])
    if len(labels)!=2:
        raise ValueError("two label lines required")
    root=Path(image_dir).expanduser().resolve() if image_dir else None
    parts=['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
           f'<meta http-equiv="Content-Security-Policy" content="{text(CSP)}">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="referrer" content="no-referrer">',
           f'<title>{title}</title><style>{CSS}</style></head><body><main>',
           f'<header><h1>{title}</h1><p class="subtitle">{text(obj.get("subtitle",""))}</p></header>',
           '<div class="label">'+''.join(f'<div>{text(l)}</div>' for l in labels)+'</div>']
    images=sequence(obj.get("images",[]))
    if images:
        parts.append('<div class="gallery">')
        budget=MAX_TOTAL
        for im in images:
            html,size=image_html(im,root,budget)
            budget-=size
            parts.append(html)
        parts.append('</div>')
    sections=sequence(obj["sections"])
    if not sections:
        raise ValueError("sections required")
    for section in sections:
        parts.append(f'<section><h2>{text(section["heading"])}</h2>')
        for paragraph in sequence(section.get("paragraphs",[])):
            parts.append(f'<p>{text(paragraph)}</p>')
        table=section.get("table")
        if table is not None:
            headers=sequence(table["headers"])
            if not headers:
                raise ValueError("empty table headers")
            parts.append('<table><thead><tr>'+''.join(f'<th>{text(h)}</th>' for h in headers)+'</tr></thead><tbody>')
            for row in sequence(table["rows"]):
                if len(sequence(row))!=len(headers):
                    raise ValueError("table row length mismatch")
                parts.append('<tr>'+''.join(f'<td>{text(c)}</td>' for c in row)+'</tr>')
            parts.append('</tbody></table>')
        parts.append('</section>')
    parts.append('<section><h2>资料来源</h2><ul>')
    for src in sequence(obj.get("sources",[])):
        parts.append(f'<li><a href="{safe_url(src["url"])}" rel="noreferrer noopener">{text(src["label"])}</a></li>')
    parts.append('</ul></section><footer>Hoya Care Skill · 资料及试养参数以正文证据说明为准。</footer></main></body></html>')
    return "\n".join(parts)+"\n"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--image-dir")
    a=p.parse_args()
    try:
        obj=json.loads(Path(a.input).read_text(encoding="utf-8-sig"))
        result=render(obj,a.image_dir)
        out=Path(a.output).expanduser()
        if out.suffix.lower() not in (".html",".htm"):
            raise ValueError("HTML output extension required")
        with out.open("x",encoding="utf-8",newline="\n") as f:
            f.write(result)
        print(json.dumps({"output":str(out.resolve())},ensure_ascii=True))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        p.error(str(exc))
if __name__=="__main__":
    main()
