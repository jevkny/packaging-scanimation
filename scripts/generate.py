#!/usr/bin/env python3
"""Deterministic vector barrier-grid generator. jeckny制作."""
import argparse, copy, math, re, sys
from decimal import Decimal, getcontext
from pathlib import Path
import xml.etree.ElementTree as E
getcontext().prec=40
NS='http://www.w3.org/2000/svg'; E.register_namespace('',NS)
def t(name): return '{'+NS+'}'+name
def el(parent,name,**attrs): return E.SubElement(parent,t(name),{k.replace('_','-'):str(v) for k,v in attrs.items()})
def fmt(v):
    d=Decimal(str(v)); return format(d.quantize(Decimal('0.000000000001')).normalize(),'f')
def dec(v):
    d=Decimal(v)
    if not d.is_finite() or d<=0: raise ValueError('尺寸必须是有限正数')
    return d
def root(w,h):
    r=E.Element(t('svg'),{'width':fmt(w)+'mm','height':fmt(h)+'mm','viewBox':f'0 0 {fmt(w)} {fmt(h)}'})
    return r
allowed={'g','path','rect','circle','ellipse','line','polyline','polygon'}
attrs={'d','x','y','width','height','rx','ry','cx','cy','r','x1','y1','x2','y2','points','transform','fill','fill-rule','stroke','stroke-width','stroke-linecap','stroke-linejoin','stroke-miterlimit','stroke-dasharray','stroke-dashoffset','opacity','fill-opacity','stroke-opacity','style','id'}
style_keys=attrs-{'style','id','d','transform','x','y','width','height','rx','ry','cx','cy','r','x1','x2','y1','y2','points'}
def safe_color(v):
    return bool(re.fullmatch(r'#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?|[a-zA-Z]+|rgb\([\d., %]+\)',v))
def convert_color(v):
    from PIL import ImageColor
    if v=='none':return v
    try: r,g,b=ImageColor.getrgb(v)[:3]
    except ValueError: raise ValueError('无法解析颜色: '+v)
    return '#000000' if .299*r+.587*g+.114*b<128 else '#ffffff'
def clean(node,color):
    name=node.tag.split('}')[-1]
    if name not in allowed: raise ValueError('请先展开 SVG 外观、文字转曲，移除不支持元素: '+name)
    o=E.Element(t(name)); a=dict(node.attrib)
    if 'style' in a:
        for p in a.pop('style').split(';'):
            if not p.strip():continue
            k,v=p.split(':',1); k=k.strip(); v=v.strip()
            if k not in style_keys:raise ValueError('请展开 SVG 样式: '+k)
            a[k]=v
    for k,v in a.items():
        if k=='id':continue
        if k not in attrs or 'url(' in v.lower() or 'javascript:' in v.lower():raise ValueError('不支持的 SVG 属性: '+k)
        if k in ('fill','stroke'):
            if not safe_color(v) or v=='currentColor':raise ValueError('请展开颜色: '+v)
            if not color:v=convert_color(v)
        if k in ('opacity','fill-opacity','stroke-opacity') and v not in ('1','1.0','100%'):
            raise ValueError('请先展开半透明效果')
        o.set(k,v)
    for c in node: o.append(clean(c,color))
    return o
def load_svg(path,w,h,color):
    raw=path.read_bytes()
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('不接受 DTD/ENTITY')
    r=E.fromstring(raw)
    if r.tag.split('}')[-1]!='svg':raise ValueError('不是 SVG')
    vb=r.get('viewBox')
    if not vb:raise ValueError('SVG 必须有 viewBox，请另存标准 SVG')
    x,y,a,b=map(float,re.split(r'[\s,]+',vb.strip()))
    if not all(map(math.isfinite,(x,y,a,b))) or min(a,b)<=0:raise ValueError('非法 viewBox')
    s=min(float(w)/a,float(h)/b); dx=(float(w)-a*s)/2-x*s;dy=(float(h)-b*s)/2-y*s
    g=E.Element(t('g'),{'transform':f'translate({fmt(dx)} {fmt(dy)}) scale({fmt(s)})'})
    # Preserve ordinary root styling, reject external CSS/complex root properties.
    group=E.Element(t('g'),{k:v for k,v in r.attrib.items() if k in ('fill','stroke','style','fill-rule','stroke-width','opacity','transform')})
    for n in r:
        if n.tag.split('}')[-1] not in ('title','desc','metadata'):group.append(n)
    g.append(clean(group,color));return g
def load_raster(path,w,h,threshold,max_px):
    from PIL import Image,ImageOps
    im=Image.open(path).convert('RGBA'); bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im)
    im=bg.convert('L');im.thumbnail((max_px,max_px));im=im.point(lambda x: 0 if x<threshold else 255)
    a,b=im.size;s=min(float(w)/a,float(h)/b); dx=(float(w)-a*s)/2;dy=(float(h)-b*s)/2
    g=E.Element(t('g'),{'transform':f'translate({fmt(dx)} {fmt(dy)}) scale({fmt(s)})'})
    # Merge identical horizontal black runs across consecutive rows.
    active={}; rects=[]; pix=im.load()
    for y in range(b):
        runs=[];x=0
        while x<a:
            if pix[x,y]:x+=1;continue
            l=x
            while x<a and not pix[x,y]:x+=1
            runs.append((l,x))
        now=set(runs)
        for k,start in list(active.items()):
            if k not in now:rects.append((k[0],start,k[1]-k[0],y-start));del active[k]
        for k in runs:active.setdefault(k,y)
    for k,start in active.items():rects.append((k[0],start,k[1]-k[0],b-start))
    d=' '.join(f'M{x} {y}h{a}v{b}h-{a}Z' for x,y,a,b in rects)
    if d:el(g,'path',fill='#000000',d=d)
    return g
def intervals(length,s,n,k):
    p=s*n;j=0
    while (a:=j*p+k*s)<length:
        yield a,min(a+s,length);j+=1

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--frames',nargs='+',required=True);ap.add_argument('--width',default='150');ap.add_argument('--height',default='55');q=ap.add_mutually_exclusive_group();q.add_argument('--slit');q.add_argument('--period');ap.add_argument('--grid-color',default='#000000');ap.add_argument('--axis',choices=['x','y'],default='x');ap.add_argument('--color',action='store_true');ap.add_argument('--threshold',type=int,default=128);ap.add_argument('--max-pixels',type=int,default=1600);ap.add_argument('--out',required=True);a=ap.parse_args()
    n=len(a.frames)
    if n<2 or n>256:raise ValueError('支持 2–256 帧')
    w,h=dec(a.width),dec(a.height);s=dec(a.period)/n if a.period else dec(a.slit or '0.35');p=s*n;L=w if a.axis=='x' else h
    if s<Decimal('0.000001') or p>L:raise ValueError('光栅周期必须小于等于画幅，且缝宽不能过小')
    if L/p>10000:raise ValueError('光栅过密，请扩大周期')
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',a.grid_color):raise ValueError('上栅颜色使用 #RRGGBB')
    if not 0<=a.threshold<=255 or not 1<=a.max_pixels<=8000:raise ValueError('非法位图参数')
    frames=[]
    for f in a.frames:
        path=Path(f)
        if path.suffix.lower()=='.svg':frames.append(load_svg(path,w,h,a.color))
        else:
            if a.color:raise ValueError('彩色位图请先矢量化为 SVG')
            frames.append(load_raster(path,w,h,a.threshold,a.max_pixels))
    base=root(w,h);mask=root(w,h);defs=el(base,'defs');el(base,'rect',x=0,y=0,width=fmt(w),height=fmt(h),fill='#ffffff')
    def strip(parent,l,r,**kw):
        if a.axis=='x':return el(parent,'rect',x=fmt(l),y=0,width=fmt(r-l),height=fmt(h),**kw)
        return el(parent,'rect',x=0,y=fmt(l),width=fmt(w),height=fmt(r-l),**kw)
    all_intervals=[]
    for k,frame in enumerate(frames):
        cp=el(defs,'clipPath',id=f'frame-{k}',clipPathUnits='userSpaceOnUse')
        ranges=list(intervals(L,s,n,k));all_intervals.extend((l,r,k) for l,r in ranges)
        for l,r in ranges:strip(cp,l,r)
        g=el(base,'g',clip_path=f'url(#frame-{k})');g.append(frame)
    j=0
    while (l:=j*p+s)<L:
        strip(mask,l,min((j+1)*p,L),fill=a.grid_color);j+=1
    # Decimal geometry: disjoint, complete frame partition and translated aperture phase.
    # A small numerical tolerance covers division into repeating decimal periods.
    eps=Decimal('1e-20');end=Decimal(0)
    for l,r,k in sorted(all_intervals):
        if abs(l-end)>eps or r<=l:raise ValueError('切片分割检查失败')
        end=r
        phase=(l-k*s)/p
        if abs(phase-phase.to_integral_value())>eps:raise ValueError('光栅相位检查失败')
    if abs(end-L)>eps:raise ValueError('覆盖范围检查失败')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    for r,name in [(base,'底图印刷.svg'),(mask,'上层光栅.svg')]:
        dest=out/name;E.ElementTree(r).write(dest,encoding='utf-8',xml_declaration=True);check=E.parse(dest).getroot();assert not any(e.tag==t('image') or e.tag==t('text') for e in check.iter())
    print(f'生成完成: {n} 帧 | 缝宽 {fmt(s)} mm | 周期 {fmt(p)} mm | 开口率 {100/n:.2f}% | 几何分割及相位检查通过；实际渲染/印刷尚需验证。')
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('错误: '+str(e))
