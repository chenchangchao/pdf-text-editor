# pdf-text-editor

[English](README_EN.md) · [![在 Agensi 免费使用](https://img.shields.io/badge/Agensi-Free-2563eb)](https://www.agensi.io/skills/pdf-text-editor-find-and-replace-pdf-text)

用 Pi Agent 或本地 Python 脚本替换 PDF 中可选中的横排文字。适合更新简历邮箱、更正手册错字、批量修改短标签。脚本移除命中的文字，沿原基线写入新文字，并将结果另存为新 PDF。

运行环境为 Python 3.10+，唯一直接运行依赖为 PyMuPDF 1.24.3+。手动安装请在仓库根目录运行 `python -m pip install -r requirements.txt`。输出目录需支持硬链接。Windows 用户请参考 [CMD 示例](README_EN.md#command-line)。

![邮箱替换前后对比](preview.png)

## 在 Pi 中使用

首次安装时，将仓库克隆到 Pi 的个人技能目录（已在 Pi 1.10.0 验证）：

```bash
git clone https://github.com/chenchangchao/pdf-text-editor.git ~/.pi/agent/skills/pdf-text-editor
```

如果已经这样安装过，以后更新只需运行：

```bash
git -C ~/.pi/agent/skills/pdf-text-editor pull --ff-only
```

在已打开的 Pi 会话里输入 `/reload`，再给出文件、页码、替换规则和输出路径。例如：

```text
/skill:pdf-text-editor 把 ~/Downloads/简历.pdf 第 1 页的 old@example.com 改成 new@example.com，只改一处，另存为 ~/Downloads/简历-修订.pdf。
```

常规替换可在一次脚本调用中完成定位、样式选择、写入和文字核对。需要检查视觉效果时，可以加上「检查修改区域的渲染效果」。

## 直接运行，无需模型 token

已知页码和替换内容时，可以在终端直接执行。请换成自己的输入文件，并选择尚未使用的输出文件名。

```bash
sh "$HOME/.pi/agent/skills/pdf-text-editor/run.sh" \
  "$HOME/Downloads/简历.pdf" "$HOME/Downloads/简历-修订.pdf" \
  --replace '{"old@example.com":"new@example.com"}' --pages 1 1 --once
```

成功时输出 `{"old@example.com": 1}`。`run.sh` 优先使用技能目录下的 `.venv/bin/python`，其次使用 [uv](https://docs.astral.sh/uv/) 自动准备依赖，最后尝试系统 `python3`。直接使用 Python 时需要安装 `pymupdf>=1.24.3`。

- `--once` 要求每条规则在所选页内合计恰好命中一次，并启用 `--verify`。零次或多次都会停止。
- `--verify` 适合批量替换。脚本重新打开临时 PDF，检查修改页的非空白字符计数和新文字起点。全部规则未命中或核对失败时不生成目标文件。部分命中时请查看每条规则的计数。
- 省略这两个选项时，零命中也会生成文件。

| 想做什么 | 参数写法 |
| --- | --- |
| 只改第 1 页 | `--pages 1 1` |
| 改第 2 至 5 页，含两端 | `--pages 2 5` |
| 改整份文档 | 省略 `--pages` |
| 一次替换多个词，或删除文字 | `--replace '{"草稿":"定稿","待删除说明":""}'` |

匹配区分大小写。每条规则会处理所选页内的全部匹配。多条规则基于同一份原文定位，可以交换两个词；不同规则命中重叠字符时，脚本会报错。

## 调整英文邮箱的字体和颜色

命令行沿用每处原文首字的颜色、基线和起始字号。纯 ASCII 文本使用 Helvetica 或 Courier，并参考原文粗体和斜体标记，其余文字使用内置简体中文字体 `china-s`。新文字过宽时字号会缩小。替代字体的字形可能与原稿有差异。

Python 接口默认使用 `china-s` 和黑色。传入 `font_name=None, text_color=None, once=True` 可复现上面的命令行行为。也可以指定 Helvetica 和灰蓝色 `#52616B`，RGB 分量按 0 到 1 传入。

在仓库根目录、已安装 PyMuPDF 的 Python 环境中运行：

```python
from pathlib import Path
from src.pdf_editor import replace_pdf_text

downloads = Path.home() / "Downloads"
counts = replace_pdf_text(
    downloads / "简历.pdf",
    downloads / "简历-修订.pdf",
    {"old@example.com": "new@example.com"},
    page_range=[0],
    font_name="helv",
    text_color=(82 / 255, 97 / 255, 107 / 255),
)
print(counts)
```

Python 的 `page_range` 接收从 **0** 开始的独立页索引。例如 `[1, 4]` 只处理第 2 和第 5 页。命令行的 `--pages` 使用从 **1** 开始的连续范围。

## 阅读和复制时的差异

新文字会追加到页面内容流末尾。它可以在页面上与原行对齐，但复制整页或用工具提取文本时，可能出现在页尾。如果 PDF 将交给简历解析器或全文检索系统，建议用实际的解析工具检查输出顺序。

脚本适用于同一行内可提取的横排文字。扫描图像、跨行短语、竖排和旋转文字超出当前范围。扫描件即使带 OCR 文字层，修改该层后图像中的旧字仍会保留。

[技能说明](SKILL.md) · [Apache 2.0 许可证](LICENSE)
