"""Export the numbered PNG pages recorded by collect.js."""
import argparse
import collections.abc
import io
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.error import HTTPError
from PIL import Image
import pymupdf as pdf
from pptx import Presentation
from pptx.util import Inches

groups = {1:'01 课程课件', 2:'02 扩展阅读', 3:'03 同学报告'}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def download(job):
    url, dest = job
    for retry in range(3):
        try:
            if dest.exists():
                try:
                    with Image.open(dest) as im:
                        im.verify()
                    return dest
                except (OSError, ValueError, SyntaxError):
                    pass
            with build_opener(NoRedirect).open(url, timeout=18) as resp:
                data = resp.read()
            with Image.open(io.BytesIO(data)) as im:
                if im.format != 'PNG' or min(im.size) < 200:
                    raise ValueError('图片格式或尺寸异常')
                im.verify()
            temp = dest.with_suffix('.part')
            temp.write_bytes(data)
            temp.replace(dest)
            return dest
        except Exception as exc:
            if retry == 2 or (isinstance(exc, HTTPError) and exc.code < 500):
                raise RuntimeError(f'{dest.name} {exc}') from exc
            time.sleep(retry + 1)

def parse(manifest):
    docs = {}
    for code, tab, pos, group, title, count, base in json.loads(manifest.read_text('utf-8-sig')):
        if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)*', code) or group not in groups:
            raise ValueError('章节编号或分类错误')
        if not all(type(v) is int and v > 0 for v in (tab, pos, count)):
            raise ValueError('页码或序号错误')
        if not re.fullmatch(r'https://s[0-9]+\.cldisk\.com/sv-[\w-]+/doc/(?:[0-9a-f]+/)+thumb',base,re.ASCII):
            raise ValueError('请重新核对页面图片路径')
        title = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', title).strip(' .')[:85]
        key = (group,tuple(map(int,code.split('.'))),tab,pos)
        row = (groups[group],f'{code}-{tab:02d}-{pos:02d} {title}',count,base)
        if key in docs and docs[key] != row:
            raise ValueError(f'{code} 同一位置出现多份文档')
        docs[key] = row
    if not docs:
        raise ValueError('文档清单为空')
    return [docs[k] for k in sorted(docs)]

def make_pdf(target, pages):
    temp = target.with_suffix('.tmp.pdf')
    with pdf.open() as doc:
        for img in pages:
            with Image.open(img) as im:
                w,h = im.size
            pg = doc.new_page(width=w*.75, height=h*.75)
            pg.insert_image(pg.rect, filename=str(img))
        doc.set_metadata({'title':target.stem})
        doc.save(temp, deflate=True, deflate_images=True)
    with pdf.open(temp) as doc:
        if len(doc)!=len(pages) or not all(pg.get_images() for pg in doc):
            raise ValueError('PDF 页数或图像校验失败')
    temp.replace(target)
    print('PDF',len(pages),target,flush=True)

def make_pptx(target, pages):
    pres = Presentation()
    with Image.open(pages[0]) as im:
        ratio = im.width/im.height
    w,h = Inches(7.5*ratio), Inches(7.5)
    pres.slide_width, pres.slide_height = w,h
    for img in pages:
        with Image.open(img) as im:
            factor = min(w/im.width,h/im.height)
            iw,ih = round(im.width*factor),round(im.height*factor)
        slide = pres.slides.add_slide(pres.slide_layouts[6])
        slide.shapes.add_picture(str(img),(w-iw)//2,(h-ih)//2,iw,ih)
    temp = target.with_suffix('.tmp.pptx')
    pres.save(str(temp))
    slides = list(Presentation(str(temp)).slides)
    if len(slides)!=len(pages):
        raise ValueError('PPTX 页数错误')
    for i,(s,img) in enumerate(zip(slides,pages),1):
        if len(s.shapes)!=1 or s.shapes[0].image.blob!=img.read_bytes():
            raise ValueError(f'PPTX 第 {i} 页内容错误')
    temp.replace(target)

def merge(folder, docs):
    target = folder/(folder.name+'（合订本）.pdf')
    temp = target.with_suffix('.tmp.pdf')
    toc, last = [], None
    with pdf.open() as merged:
        for group, title, count, base in docs:
            if group != last:
                toc.append([1,group,len(merged)+1])
                last = group
            toc.append([2,title,len(merged)+1])
            with pdf.open(folder/'PDF'/group/(title+'.pdf')) as part:
                if len(part)!=count:
                    raise ValueError(title)
                merged.insert_pdf(part)
        merged.set_toc(toc,collapse=2)
        merged.set_pagemode('UseOutlines')
        merged.save(temp)
    with pdf.open(temp) as check:
        if len(check)!=sum(d[2] for d in docs) or check.get_toc()!=toc:
            raise ValueError('合订本校验失败')
        print('合订本',len(docs),'份',len(check),'页',target)
    temp.replace(target)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('manifest',type=Path)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--merge', action='store_true')
    parser.add_argument('--pdf-only', action='store_true')
    args = parser.parse_args()
    docs = parse(args.manifest)
    out = args.folder.resolve()
    cache = args.manifest.resolve().parent/'pages'
    failures = []
    with ThreadPoolExecutor(max_workers=7) as pool:
        for group, title, count, base in docs:
            try:
                src = cache.joinpath(*base[8:].split('/'))
                src.mkdir(parents=True,exist_ok=True)
                jobs = [(f'{base}/{k}.png',src/f'{k:04}.png') for k in range(1,count+1)]
                pages = list(pool.map(download,jobs))
                for fmt, fn in [('PDF',make_pdf),('PPTX',make_pptx)]:
                    if fmt=='PPTX' and args.pdf_only:
                        continue
                    dest = out/fmt/group/(title+'.'+fmt.lower())
                    dest.parent.mkdir(exist_ok=True,parents=True)
                    fn(dest,pages)
            except Exception as err:
                failures.append(title)
                print('未完成',title,err,flush=True)
    if failures:
        raise SystemExit('待补齐 '+', '.join(failures))
    if args.merge:
        merge(out,docs)

if __name__ == '__main__':
    main()
