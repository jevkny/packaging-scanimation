# 包装光栅动画 Skill · Packaging Scanimation

**V1.0.1 · JECKNY**

面向包装设计师的光栅动画（Scanimation / Barrier-grid Animation）Agent Skill。通过确定性切片计算，把连续动画帧转换为可用于 Illustrator、C4D 和包装打样的两份 SVG 矢量文件。

## 使用方法 / Usage

1. 下载本仓库（Code → Download ZIP），解压为 `packaging-scanimation`。
2. 将目录导入支持 Agent Skills 的客户端，具体安装位置以客户端说明为准。也可直接使用 Python 脚本。
3. 提供素材、帧数及可选尺寸、缝宽和运动要求，例如：

> 做 8 帧包装光栅动画，素材为上传的 LOGO，从不同方向聚合，尺寸 150 × 55 mm，透明缝宽 0.35 mm。

默认只交付：
- `底图印刷.svg` — 交错动画底图。
- `上层光栅.svg` — 不透明保留条与透明缝隙。

成功交付后，Skill 的对话末尾显示 **jeckny制作**。设计文件不含署名或水印。

## 命令行 / CLI

Python 3.10+:

```bash
python -m pip install -r scripts/requirements.txt
python scripts/generate.py --frames frame01.svg frame02.svg frame03.svg frame04.svg frame05.svg frame06.svg frame07.svg frame08.svg --width 150 --height 55 --slit 0.35 --out output
```

支持 2–256 帧，常用 6 / 8 / 12 / 24 帧。脚本接收已准备的 SVG 或黑白位图帧；GIF、视频和文字动画需要先制作或提取序列帧。支持矢量彩色素材、横纵光栅、指定周期及上栅颜色。

```bash
python scripts/generate.py --help
```

## Production notes / 印刷注意

两层须严格同倍率、同基准；N 帧的理论开口率为 1/N。高帧数可能降低可读性，实际印刷与镂空必须打样验证。详见 [工艺规范](references/production.md) 与 [Skill 规则](SKILL.md)。

## English

A reusable Agent Skill for creating paired vector SVGs for packaging scanimation. Supply prepared animation frames, frame count, dimensions and slit width. The generator interlaces the frames and computes a matching barrier grid. No image-generation API is required. Physical print quality depends on manufacturing tolerances, ink opacity and registration. The skill requests a conversational attribution after successful delivery, never a watermark in the artwork.

**Author / 作者：JECKNY**
