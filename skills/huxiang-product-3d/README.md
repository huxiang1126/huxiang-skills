# huxiang-product-3d

让 AI 只用代码做出一件有真实尺寸、近看不穿帮的硬质产品模型。

你给一句话，比如“做一块 40 毫米的潜水表”。AI 写一份 Blender 的 Python 脚本，跑出来是一个每个零件都独立、材质全部算出来的三维模型，带摄影棚灯光的预览图，和一个可以直接用的 GLB 文件。没有手工建模，没有一张贴图。

![腕表示例](docs/images/watch.jpg)

上面这块表是 188 行代码，219 个零件。

## 用它搭出来的一座乐园

**在线试玩：https://huxiang1126.github.io/huxiang-skills/park/**

九个游乐设施、一座大门、喷泉、小吃车和树，全部是 `kit/examples/` 里的脚本生成的。进园时天快黑了，设施都暗着。点一个设施把它点亮，它就转起来、响起八音盒；还能坐上去，从木马、吊舱、秋千或过山车的座位上看乐园。九个全部点亮后放烟花。

![旋转木马](docs/images/carousel.jpg)

![摩天轮](docs/images/ferris.jpg)

| 设施 | 脚本 | 看点 |
|---|---|---|
| 旋转木马 | `carousel.py` | 18 匹马，每匹八十多个零件：鬃毛、尾巴、鞍垫、笼头 |
| 摩天轮 | `ferris.py` | 16 个吊舱只做 4 个原件，其余共用几何 |
| 飞椅 | `swing.py` | 24 把椅子，转起来往外甩 |
| 过山车 | `coaster.py` | 跑道是一条闭合曲线，倾斜角按弯道算；车速在网页里按高度算 |
| 马戏团 | `circus.py` | 两层条纹篷顶，彩旗从顶上拉到四周 |
| 跳楼机 | `tower.py` | 全园最高，33.6 米 |
| 海盗船 | `ship.py` | 船身是沿曲线蒙出来的 |
| 咖啡杯 | `teacups.py` | 转台转，每只杯子自己转 |
| 热气球转盘 | `balloons.py` | 八只条纹气球 |
| 大门、路灯 | `gate.py` | |
| 喷泉、小吃车、树、长椅 | `scenery.py` | |

共同的风格（同一组粉彩、同一种金、同一种灯泡、黄昏的布景）在 `kit/park.py`，每个设施的脚本开头写一句 `from park import *`。

自己搭一遍：

```bash
for n in carousel ferris swing coaster circus gate tower ship teacups balloons scenery; do
  blender -b --factory-startup -P kit/examples/$n.py -- --glb out/kit/$n.glb
done
python3 kit/park_page.py site        # 网页和模型都放进 site/，用任何静态服务器打开
python3 -m http.server -d site 8000
```

想看单个设施的黄昏渲染图，给它的脚本加 `--hero`。

## 它解决什么

让 AI 写 Blender 脚本并不难，难的是做出来的东西像不像。这个项目把“像”拆成了三件可以检查的事：

- **造法对。** 产品拆成五种做法：拉伸的、车出来的、方块圆柱、绕圈排的、字。每种做法一个函数，剩下的是量尺寸、填坐标。
- **质感对。** 九种程序化材质（缎面金属、抛光金属、太阳纹、珐琅、皮、镀膜玻璃、表镜、夜光等），一套按物体大小自动缩放的摄影棚灯。
- **自己会查。** 一个命令报出零件数、面数、长宽高、有没有落地、有没有空零件；另一个命令从几个角度渲一遍拼成一张图，AI 自己看、自己改。

它适合相机、腕表、钢笔、音箱、咖啡机、键盘这类硬的、有尺寸的东西。动物、人物、布料做不了。

## 用法

需要 [Blender](https://www.blender.org/download/) 4.2 以上，命令行里能直接敲 `blender`。

先拿到代码（它在 huxiang-skills 合集的一个子文件夹里），下面的命令都在这个文件夹里跑：

```bash
git clone https://github.com/huxiang1126/huxiang-skills.git
cd huxiang-skills/skills/huxiang-product-3d
```

```bash
blender -b --factory-startup -P kit/examples/watch.py -- --preview
```

几分钟后 `out/kit/watch_sheet.png` 就是上面那张图。导出模型：

```bash
blender -b --factory-startup -P kit/examples/watch.py -- --glb out/kit/watch.glb
```

做别的东西，照 `kit/examples/watch.py` 写一个新脚本。每一步的道理在 [docs/做一个产品模型.md](docs/做一个产品模型.md)。

### 当成 Claude Code 的 skill 用

把 `skills/huxiang-product-3d` 这个文件夹复制到 `~/.claude/skills/huxiang-product-3d/`，然后直接说：

> 用 huxiang-product-3d 做一支钢笔。先把尺寸列给我看。

`SKILL.md` 里写了它该按什么顺序做、踩过哪些坑。

## 一个完整的例子：一条 108 秒的片子

`film/` 是短片《最后一张图纸》的全部源码。片子里有一台徕卡 M3：三视图自己画出来，320 个零件按工序一个个落下装好。没有拍摄，没有素材库，每一帧都是代码算出来的，配乐也是。

![成片截图](docs/images/film.jpg)

它演示了模型做出来之后还能做什么：从模型算三视图线稿、按零件名字排装配动画、把镜头写成函数、让渲染可以中断续跑、让配乐和画面读同一张时间表。[docs/怎么做的.md](docs/怎么做的.md) 从头讲了一遍。

想自己渲，另外需要 Python 3 加 `numpy scipy opencv-python pillow`，以及 ffmpeg。先看一张静帧：

```bash
blender -b --factory-startup -P film/src/act1.py -- --res 960x540 --samples 24 --stills 12.0
```

图在 `film/out/stills/`。渲全片：

```bash
bash film/src/render_film.sh
```

在 Apple M5 上 6 到 14 秒一帧，全片 2585 帧，要跑几个小时，可以中断续跑。

两点说明。片中的字体是 macOS 自带的宋体、DIN Condensed、Courier New、Didot，路径在 `film/src/common.py` 开头，别的系统要换。各幕的脚本都单独跑通过，`render_film.sh` 这个总脚本是事后整理的，没有从头到尾完整跑过一遍。

## 目录

```
SKILL.md               给 AI 的工作说明
kit/pk.py              建模工具包
kit/park.py            乐园的共同风格
kit/park_page.html     乐园网页（点亮、坐上去、八音盒、烟花）
kit/examples/watch.py  示例：40 毫米潜水表
kit/examples/*.py      九个游乐设施、大门、点缀
film/src/              短片的脚本，一幕一个
film/assets/           Leica M3 模型和由它算出来的线稿、零件数据、数字图集
docs/                  两篇说明
```

## 来源和授权

- 代码用 MIT 授权，由 Claude 编写。
- 片中的 Leica M3 模型来自 [willitblender.dev](https://willitblender.dev/assets/61537be9-b3a1-42e5-ba7d-09828460f78a)，CC0。`kit/` 的做法是读了那个页面上公开的生成脚本之后自己重写的。
- 帧序列续渲、先出静帧、时间表驱动配乐这几个做法学自 [Nyxera0x/blueprint](https://github.com/Nyxera0x/blueprint)（MIT）。
