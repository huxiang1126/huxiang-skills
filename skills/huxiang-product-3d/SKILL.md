---
name: huxiang-product-3d
description: 用纯代码（Blender Python）做硬质产品的三维模型：相机、腕表、钢笔、音箱、咖啡机、键盘这类有真实尺寸的东西。每个零件是独立对象，材质全部程序化（不用一张贴图），自带摄影棚灯光、多角度预览拼图、尺寸和落地体检，导出 GLB。用户说“做个 3D 模型”“用代码建一个……”“做个产品渲染图”“导出 GLB”“Blender 建模”“硬表面”“把这个产品做成 3D”“做一条产品自己装起来的片子”时使用。不适合动物、人物、布料这类有机形体。
---

# 用代码做产品模型

一件产品 = 一份 Python 脚本。没有手工建模，没有贴图。你写脚本，Blender 跑，你看图，你改。

`SKILL_DIR` 是这个文件所在的文件夹。产出在 `SKILL_DIR/out/kit/`。

## 需要

- Blender 4.2 以上，命令行能敲 `blender`（在 5.2、Apple M5 上跑通；没有显卡会自动用 CPU）。
- 只做模型不需要别的。渲 `film/` 里的短片另外要 Python 3（numpy、scipy、opencv-python、pillow）和 ffmpeg。

## 先跑通示例

```bash
blender -b --factory-startup -P "$SKILL_DIR/kit/examples/watch.py" -- --preview
```

`out/kit/watch_sheet.png` 是一块潜水表的六格预览。看过这张图再往下做。

## 做一件新东西的顺序

1. **先把东西读成数字。** 总长宽高、每个主要部件的直径和厚度，单位毫米，列出来给用户确认。没有官方数据就找参考图估，并说明是估的。这一步不做，后面的比例一定不对。
2. **拆做法。** 问每个部分“它是怎么造出来的”：
   - 车床车的（镜头环、表壳、旋钮、瓶身）→ `lathe`，给一条截面 `[(沿轴位置, 半径), ...]`
   - 冲压、铣出来的薄片或有固定截面的（机身、表耳、指针、表带）→ `slab`，一圈轮廓拉出厚度
   - 方的、圆的小件 → `box`、`cyl`
   - 绕一圈重复的（刻度、时标、螺丝孔）→ `radial`
   - 防滑纹、币纹 → `lathe(..., knurl=)`；要每根独立 → `knurl_bars`
   - 字 → `text`；沿圆弧 → `text_ring`；贴在圆柱面上 → `text_band`
   - 弯管（提手、表扣、线）→ `tube`
3. **起名字。** 零件和材质都用人话命名（"Bezel coin edge"、"Sapphire crystal"）。后面改零件、换材质、排装配顺序全靠名字。
4. **一个部位一个部位写。** 换部位时设 `K.STAGE[0] = "dial"`。每写完一段跑一次（不带参数只建模和体检，几秒钟），读那行 `CHECK`。
5. **看图。** 带 `--preview` 跑，打开拼图看。特写点用 `closeups=` 指到你不放心的地方。哪里不像就改脚本，再渲，直到你自己满意。不要没看图就说做完了。
6. **交付。** `--glb 路径` 导出，旁边会有一份零件清单 JSON。

新脚本照 `kit/examples/watch.py` 的结构写，放在 `kit/examples/` 下。

## 踩过的坑

- **单位是米。** 毫米用 `mm(40)`。尺寸对了，景深、灯光、倒角才对。
- **截面的半径不能是 0。** 实心的东西用 `cyl`，或者让截面留一个很小的内孔。
- **倒角默认就有。** `box`、`cyl`、`slab` 都带 0.15–0.35 毫米的倒角，棱边才接得住高光。只有贴在表面上的印字、刻度才传 `bevel=0`。
- **透明罩子用 `crystal`，不要自己拿 Principled 调透射。** 关了焦散以后，普通玻璃底下的东西是黑的；`crystal` 让阴影光线直接穿过去。
- **薄片叠在一起要留缝。** 印字、刻度比底面高 0.01–0.03 毫米，不然会闪。
- **`check` 报尺寸是两米，说明有零件没生成出来**（曲线类对象没求值时包围盒是 ±1 米）。看 `problems` 里的“空零件”。
- **一次只跑一个 Blender 渲染。** 两个同时跑会一起显存溢出。
- **特写会糊。** 物距几厘米时景深只有零点几毫米，`preview` 的特写已经用了 f/32；自己架机位时记得收光圈。
- **不做品牌。** 没有授权就不要照着某个牌子的商标、字标、专有外观做，做原创款式。

## 想拍成片子

`film/` 是一条 108 秒短片的完整源码：一台相机的三视图自己画出来、320 个零件按工序落下装好，后面还有四幕。它演示了模型之后的事怎么做：从模型算三视图线稿（`film/src/make_outlines.py`）、按名字分工序排装配动画（`film/src/act1.py`）、镜头写成函数、帧序列可续渲、配乐读同一张时间表合成。讲解在 `docs/怎么做的.md`。

## 函数速查

建模：`box` `cyl` `slab` `lathe` `radial` `knurl_bars` `text` `text_ring` `text_band` `tube` `screw`，辅助 `rounded_rect` `arc` `clock` `mm`
材质：`satin_metal` `polished_metal` `sunburst` `enamel` `matte` `leather` `coated_glass` `crystal` `lume`
收尾：`ground` `check` `preview` `export_glb` `dump_parts`

每个函数在 `kit/pk.py` 里有一句说明。方法的来龙去脉在 `docs/做一个产品模型.md`。
