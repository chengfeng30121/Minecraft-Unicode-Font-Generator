import freetype
import numpy as np
from PIL import Image
import argparse
import os
import mmap
import multiprocessing as mp
import inspect
import builtins
from colorama import init, Fore
from typing import Tuple

init(autoreset=True)
prefixes = {
    "proc_worker": Fore.GREEN + "[worker]" + Fore.RESET,
    "main": Fore.GREEN + "[main]" + Fore.RESET,
    "_": Fore.GREEN + "[entrypoint]" + Fore.RESET,
}

old_print = builtins.print
def nprint(*args, end="\n", file=None, flush=False):
    previous_function_name = inspect.stack()[1].function
    prefix = prefixes.get(previous_function_name, prefixes["_"])
    old_print(prefix, *args, end=end, file=file, flush=flush)
builtins.print = nprint


class GrayColorConverter:
    def __call__(self, color: int) -> Tuple[int, int]:
        return (0xFF, color)


def clear_image(image: np.ndarray, N: int):
    converter = GrayColorConverter()
    for i in range(N):
        for j in range(N):
            image[i, j] = converter(0)


class FontPack:
    def __init__(
        self,
        fontname: str,
        fontindex: int,
        base_size: int,
        font_size: int,
        light_mode: int,
    ):
        self.image = np.zeros((base_size * 16, base_size * 16, 2), dtype=np.uint8)
        self.ft = FreeTypeWrapper(
            self.image, fontname, fontindex, base_size, font_size, light_mode
        )
        self.base_size = base_size


class FreeTypeWrapper:
    def __init__(
        self,
        image: np.ndarray,
        fontname: str,
        fontindex: int,
        base_size: int,
        font_size: int,
        light_mode: int,
    ):
        self.face = freetype.Face(fontname, index=fontindex)
        self.face.set_char_size(font_size * 64)
        self.image = image
        self.base_size = base_size
        self.light_mode = light_mode
        self.baseline = abs(self.face.descender) * font_size // self.face.units_per_EM
        self.render_mode = [
            freetype.FT_LOAD_TARGET_NORMAL,
            freetype.FT_LOAD_TARGET_LIGHT,
            freetype.FT_LOAD_TARGET_MONO,
        ][light_mode]

    def gen_start(self, i: int, glyph: np.ndarray):
        for x in range(16):
            for y in range(16):
                ch = i * 256 + x * 16 + y
                self.gen_char(ch)
                self.draw_to(x, y, glyph, ch, self.is_fullwidth(ch))

    def gen_char(self, c: int):
        glyph_index = self.face.get_char_index(c)
        self.face.load_glyph(glyph_index, freetype.FT_LOAD_RENDER | self.render_mode)

    def draw_to(self, x: int, y: int, glyph: np.ndarray, ch: int, fw: bool):
        bitmap = self.face.glyph.bitmap
        if bitmap.buffer is None:
            return
        cols = min(bitmap.width, self.base_size)
        rows = min(bitmap.rows, self.base_size)
        xoffset = max(
            self.base_size
            - (self.baseline + self.face.glyph.metrics.horiBearingY // 64),
            0,
        )
        yoffset = max(self.face.glyph.bitmap_left, 0)
        xoffset -= max(xoffset + rows - self.base_size, 0)
        yoffset -= max(yoffset + cols - self.base_size, 0)
        glyph_data = (
            0x0F
            if fw
            else (
                min(int(yoffset * 0xF / self.base_size), 0xF) * 16
                + min(int((yoffset + cols) * 0xF / self.base_size), 0xF)
            )
        )
        if glyph is not None:
            glyph[ch] = glyph_data
        buffer = bitmap.buffer
        pitch = bitmap.pitch
        pixel_mode = bitmap.pixel_mode
        converter = GrayColorConverter()
        if pixel_mode == freetype.FT_PIXEL_MODE_MONO:
            for i in range(rows):
                for j in range(cols):
                    byte = buffer[i * pitch + (j // 8)]
                    bit = (byte & (128 >> (j % 8))) != 0
                    self.image[
                        x * self.base_size + i + xoffset,
                        y * self.base_size + j + yoffset,
                    ] = converter(0xFF if bit else 0)
        elif pixel_mode == freetype.FT_PIXEL_MODE_GRAY:
            for i in range(rows):
                for j in range(cols):
                    self.image[
                        x * self.base_size + i + xoffset,
                        y * self.base_size + j + yoffset,
                    ] = converter(buffer[i * pitch + j])

    def is_fullwidth(self, ch: int) -> bool:
        return (
            (0x3000 <= ch <= 0x30FF)
            or (0x4E00 <= ch <= 0x9FAF)
            or (0xFF00 <= ch <= 0xFFEF)
        )


def generate(
    pack: FontPack, i: int, glyph: np.ndarray, filename: str, skip_none: bool = False
) -> bool:
    image, ft, base_size = pack.image, pack.ft, pack.base_size
    clear_image(image, base_size * 16)
    ft.gen_start(i, glyph)

    if skip_none and np.max(image[:, :, 1]) == 0:
        # page is fully blank (no glyphs drawn)
        return False

    # Convert to PIL Image and save
    img = Image.fromarray(image, mode="LA")
    img.save(filename)
    return True


def proc_worker(args):
    pack, target, glyph, tid, start, end, pe_mode, skip_none = args
    print("starting")
    filename_prefix = os.path.join(target, "glyph_" if pe_mode else "unicode_page_")
    for i in range(start, end + 1):
        id_str = f"{i:02X}" if pe_mode else f"{i:02x}"
        filename = filename_prefix + id_str + ".png"
        saved = generate(pack, i, glyph, filename, skip_none)
        progress = ((i - start) / (end - start)) * 100
        if saved:
            print(
                f"generated {Fore.MAGENTA}{id_str}{Fore.RESET}{Fore.YELLOW} ({progress:6.2f}%)",
                end="\r",
            )
        else:
            print(
                f"skipped  {Fore.MAGENTA}{id_str}{Fore.RESET}{Fore.YELLOW} ({progress:6.2f}%)",
                end="\r",
            )
    print()
    print("finished!")


def proc(
    pack: FontPack,
    target: str,
    glyph: np.ndarray,
    thread: int,
    pe_mode: bool,
    skip_none: bool,
):
    if thread == 0:
        proc_worker((pack, target, glyph, 0, 0, 0xFF, pe_mode, skip_none))
        return True

    splice = 0xFF // (thread + 1)
    processes = []
    for t in range(thread + 1):
        start = t * splice
        end = 0xFF if t == thread else (t + 1) * splice - 1
        p = mp.Process(
            target=proc_worker,
            args=((pack, target, glyph, t, start, end, pe_mode, skip_none),),
        )
        processes.append(p)
        p.start()

    for p in processes:
        p.join()
        if p.exitcode != 0:
            raise RuntimeError("sub process failed")

    return True


def get_first_char(utf8: str) -> int:
    first = ord(utf8[0])
    if first >> 7 == 0:
        len_ = 1
    elif first & 0xE0 == 0xE0:
        len_ = 3
    elif first & 0xC0 == 0xC0:
        len_ = 2
    else:
        raise RuntimeError("Character is not in range(UCS2)")

    unicode_val = first << len_ >> len_
    for i in range(1, len_):
        unicode_val <<= 6
        unicode_val += ord(utf8[i]) & 0x3F
    return unicode_val


def main():
    parser = argparse.ArgumentParser(description="Minecraft Unicode Font Generator")
    parser.add_argument("-i", "--input", default="font.ttf", help="Input font")
    parser.add_argument("-o", "--output", default="out", help="Output directory")
    parser.add_argument(
        "-g", "--graph", default="glyph_sizes.bin", help="Output glyph File"
    )
    parser.add_argument("-f", "--font_size", type=int, default=14, help="Font size")
    parser.add_argument("--font_index", type=int, default=0, help="Font index")
    parser.add_argument(
        "-b",
        "--base_size",
        type=int,
        default=16,
        help="Unit size (must be larger than font size)",
    )
    parser.add_argument(
        "-s",
        "--skip_none",
        action="store_true",
        help="Skip pages that contain no glyphs (empty)",
    )
    parser.add_argument(
        "-t",
        "--thread",
        type=int,
        default=0,
        help="Thread(0 will disable this feature)",
    )
    parser.add_argument(
        "-l",
        "--light",
        action="count",
        default=0,
        help="Render Text in light mode(double -l will enable mono mode)",
    )
    parser.add_argument("-p", "--pe", action="store_true", help="Pocket Edition Mode")
    parser.add_argument("-v", "--preview", default="", help="Generate a preview page")

    args = parser.parse_args()

    if args.base_size < args.font_size:
        raise RuntimeError("Unit size must be large than Font size!")

    if not os.path.exists(args.input):
        raise RuntimeError("font not exist!")

    font_pack = FontPack(
        args.input, args.font_index, args.base_size, args.font_size, args.light
    )

    if args.preview:
        print("Generating Preview...")
        generate(
            font_pack,
            get_first_char(args.preview) >> 8,
            None,
            args.output + "_preview.png",
        )
        print("Preview Image Generated.")
        return

    if not os.path.exists(args.output):
        os.makedirs(args.output)

    # Create glyph file
    with open(args.graph, "wb") as f:
        f.seek(0x10000 - 1)
        f.write(b"\x00")

    with open(args.graph, "r+b") as f:
        map_ = mmap.mmap(f.fileno(), 0x10000, access=mmap.ACCESS_WRITE)

    print("Starting jobs...")

    if proc(
        font_pack,
        args.output,
        np.frombuffer(map_, dtype=np.uint8),
        args.thread,
        args.pe,
        args.skip_none,
    ):
        print("All jobs finished!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\r")
        print("KeyboardInterrupt.")
    except Exception as e:
        print("\r" + Fore.RED + "[entrypoint] Error: " + str(e))
        # import traceback
        # traceback.print_exc()

