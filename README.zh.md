# Minecraft Unicode 字体生成器

[English](README.md)

这是一个用于生成 Minecraft Unicode 字体的简单工具。

## 用法
```bash
pip install -r requirements.txt
python main.py -i /path/to/your/font.ttf -g graph.bin -o output -t 4 -b 16 -f 16 -l
# 或者 python main.py -i /path/to/your/font.ttf
```

## 选项
- `-i` 或 `--input`：字体文件路径。
- `-g` 或 `--graph`：glyph 大小记录文件路径。
- `-o` 或 `--output`：输出目录。
- `-f` 或 `--font_size`：字体大小。
- `--font_index`：字体索引。
- `-b` 或 `--base_size`：字符单元大小（必须大于字体大小）。
- `-s` 或 `--skip_none`：跳过完全空白的页（没有任何字体）。
- `-t` 或 `--thread`：线程数量（0 表示不使用多进程）。
- `-l` 或 `--light`：使用亮模式渲染。
- `-p` 或 `--pe`：Pocket Edition 模式。
- `-v` 或 `--preview`：生成预览页面。
- `-h` 或 `--help`：显示帮助信息。

## 贡献
本工具基于 [Minecraft Unicode Font Generator](https://github.com/codehz/minecraft-unicode-font-generator)（作者：codehz）。
原工具使用 C++11 编写，在 Windows 上构建运行有一定难度，本项目是该工具的 Python 版本，可在支持 Python 3.9+ 的平台上运行。

## 许可证
本项目基于 [Minecraft Unicode Font Generator](https://github.com/codehz/minecraft-unicode-font-generator)，采用 GPL-3.0 许可证发布。

如有问题，欢迎创建 issue 或 pull request。
