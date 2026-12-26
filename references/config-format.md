# 标注脚本配置格式

`<技能目录>/scripts/annotate.py` 接受一个 JSON 配置文件路径，或直接用命令行参数。输出为带红框、编号徽标、箭头与底部提示条的 PNG。

## JSON 字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `input` | string | 原始截图路径（必填） |
| `output` | string | 标注成品路径（必填） |
| `boxes` | array | 红框列表，见下 |
| `arrows` | array | 箭头列表，见下 |
| `tag` | string | 横幅左侧红底标签，如「第 1 步」「替代做法」「完成」 |
| `banner` | string | 横幅主文字，描述本步动作 |
| `banner_rect` | array | 可选，`[x1, y1, x2, y2]` 自定义横幅位置；目标靠近底部时必用 |
| `banner_h` | number | 可选，默认横幅高度 84 像素 |

`boxes` 每项：`{"x": 100, "y": 50, "w": 80, "h": 40, "num": "1"}`。坐标基于**图片真实像素**，`num` 为右上角红圈编号，可省略。

`arrows` 每项：`{"from": [x1, y1], "to": [x2, y2]}`。

## 示例

```json
{
  "input": "./step01_source.png",
  "output": "./screenshot-tutor/demo/step01.png",
  "boxes": [
    {"x": 1062, "y": 6, "w": 66, "h": 42, "num": "1"}
  ],
  "arrows": [],
  "tag": "第 1 步",
  "banner": "点击右上角「+」号，选择 New repository"
}
```

目标位于底部时，把横幅移到左侧空白处：

```json
{
  "input": "./step06_source.png",
  "output": "./screenshot-tutor/demo/step06.png",
  "boxes": [{"x": 104, "y": 810, "w": 143, "h": 41, "num": "1"}],
  "tag": "最后一步",
  "banner": "点绿色「Commit changes」保存",
  "banner_rect": [350, 800, 1285, 880]
}
```

## 命令行等价写法

```bash
python <技能目录>/scripts/annotate.py --input ./source.png --output ./step01.png \
  --box 1062,6,66,42:1 --tag "第 1 步" \
  --banner "点击右上角「+」号，选择 New repository"
```

## 定位建议

1. 先用 Pillow 读取真实尺寸：`Image.open(path).size`。
2. 不确定按钮边界时，裁剪目标所在区域并查看，再按裁剪偏移量换算回整图坐标。
3. 生成标注图后查看一次，确认红框精准套住目标、横幅没有遮挡按钮，再交付给用户。
