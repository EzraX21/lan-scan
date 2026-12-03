# 演示 GIF 是怎么做的

GIF 里是**真机输出**：asciinema 录终端，agg 转 GIF，等宽字体用
[Maple Mono NF CN](https://github.com/subframe7536/maple-font)（带 CJK 与 Nerd Font 图标）。

```bash
# 0) 下载字体（MapleMono-NF-CN.zip），解压到 ./fonts
# 1) 在真实环境里跑一遍 README 里的命令，录成 cast
asciinema rec --cols 118 --rows 26 -c "bash demo.sh" demo.cast

# 2) 转 GIF：文本用 Maple，emoji 用 Noto Color Emoji，压帧率控制体积
agg --font-dir fonts \
    --text-font-family "Maple Mono NF CN" \
    --emoji-font-family "Noto Color Emoji" \
    --fps-cap 12 --speed 1.15 \
    demo.cast docs/demo.gif
```

要点：

- 终端至少 118 列。表格 4 列 + 协议特征串，窄了 rich 会折行，边框会错位。
- `--fps-cap 12` 把 GIF 控制在 200 KB 以内（pre-commit 上限 500 KB）。
- 录之前确认假设备/真机都在线，演示里不要出现报错画面。
