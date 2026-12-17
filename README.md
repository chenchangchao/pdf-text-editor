# pdf-text-editor

用 Pi Agent 或本地 Python 脚本替换 PDF 中可选中的横排文字。适合更新简历邮箱、更正手册错字、批量修改短标签。脚本移除命中的文字，沿原基线写入新文字，并将结果另存为新 PDF。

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
/skill:pdf-text-editor 把 ~/Downloads/简历.pdf 第 1 页的 old@example.com 换成 new@example.com，保存为 ~/Downloads/简历-修订.pdf。核对命中次数和第一页的新旧邮箱，只回复输出路径和次数；有异常再说明。
```

如果只需常规替换，这样指定核对范围可以减少来回确认和长篇输出。如果还要贴近原稿样式，可在请求末尾加上「沿用邮箱的字号和颜色，检查修改区域的渲染效果」。

## 直接运行，无需模型 token

已知页码和替换内容时，可以在终端直接执行。以下命令使用 [uv](https://docs.astral.sh/uv/) 提供 Python 依赖环境，路径沿用上面的 Pi 安装位置。请换成自己的输入文件，并选择尚未使用的输出文件名。

```bash
uv run --no-project --with 'pymupdf>=1.24.3' python \
  "$HOME/.pi/agent/skills/pdf-text-editor/src/pdf_editor.py" \
  "$HOME/Downloads/简历.pdf" "$HOME/Downloads/简历-修订.pdf" \
  --replace '{"old@example.com":"new@example.com"}' --pages 1 1
```

命中一次时，终端输出 `{"old@example.com": 1}`。零次也会生成输出文件，请以计数判断是否改到了目标文字。已有 PyMuPDF 环境时，可以用该环境的 `python` 直接执行同一脚本。

| 想做什么 | 参数写法 |
| --- | --- |
| 只改第 1 页 | `--pages 1 1` |
| 改第 2 至 5 页，含两端 | `--pages 2 5` |
| 改整份文档 | 省略 `--pages` |
| 一次替换多个词，或删除文字 | `--replace '{"草稿":"定稿","待删除说明":""}'` |

匹配区分大小写。每条规则会处理所选页内的全部匹配。多条规则基于同一份原文定位，可以交换两个词；不同规则命中重叠字符时，脚本会报错。

## 调整英文邮箱的字体和颜色

默认字体是内置简体中文字体 `china-s`，颜色为黑色。脚本从原字号起算，新文字超出原区域宽度时会缩小字号。英文邮箱在默认字体下可能显得过小。原稿使用无衬线拉丁字体时，可以通过 Python 接口指定 Helvetica（`helv`）。下面的示例使用灰蓝色 `#52616B`，RGB 分量按 0 到 1 传入。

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
