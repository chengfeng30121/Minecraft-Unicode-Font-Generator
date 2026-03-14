# Minecraft Unicode Font Generator

[中文说明](README.zh.md)

This is a simple tool to generate a Minecraft Unicode font.

## Usage
```bash
pip install -r requirements.txt
python main.py -i /path/to/your/font.ttf -g graph.bin -o output -t 4 -b 16 -f 16 -l
# or python main.py -i /path/to/your/font.ttf
```

## Options
- `-i` or `--input`: The path to the font file.
- `-g` or `--graph`: The path for the graph file.
- `-o` or `--output`: The output directory.
- `-f` or `--font_size`: The font size.
- `--font_index`: The font index.
- `-b` or `--base_size`: The unit size (must be larger than font size).
- `-s` or `--skip_none`: Skip pages that contain no glyphs (empty).
- `-t` or `--thread`: The number of threads to use.
- `-l` or `--light`: Render text in light mode.
- `-p` or `--pe`: Pocket Edition Mode.
- `-v` or `--preview`: Generate a preview page.
- `-h` or `--help`: Show help.

## Tribution
This tool is based on [Minecraft Unicode Font Generator](https://github.com/codehz/minecraft-unicode-font-generator) by [codehz](https://github.com/codehz).
The original tool is a great tool, but it is written in C++ 11, which is not easy to build and run (especially on Windows). So this project is a Python version of the tool. You can run it on any platform that supports Python 3.9+.

## License
This project is extended from [Minecraft Unicode Font Generator](https://github.com/codehz/minecraft-unicode-font-generator) and is licensed under the GPL-3.0 License. You can use it under the same license.

If you have any problems, welcome to create issues or pull requests.
