"""数字图集：一整张随机权重（浮点数）。R = 全部数字；G = 少数高亮（约 7%）。由代码生成，不是照片。"""
import os, random
from PIL import Image, ImageDraw, ImageFont
A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
S = 4096
random.seed(2017)
font = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", 40)
R = Image.new("L", (S, S), 0); G = Image.new("L", (S, S), 0)
dr, dg = ImageDraw.Draw(R), ImageDraw.Draw(G)
y = 6
while y < S - 40:
    x = random.randint(0, 30)
    while x < S - 150:
        v = random.gauss(0, 0.6)
        s = f"{v:+.3f}".replace("+", " ") if random.random() < 0.8 else f"{v:+.2f}".replace("+", " ")
        w = dr.textlength(s, font=font)
        dr.text((x, y), s, fill=random.randint(120, 255), font=font)
        if random.random() < 0.07:
            dg.text((x, y), s, fill=255, font=font)
        x += int(w) + random.randint(26, 44)
    y += 52
Image.merge("RGB", (R, G, Image.new("L", (S, S), 0))).save(os.path.join(A, "weights_atlas.png"))
print("atlas ok")
