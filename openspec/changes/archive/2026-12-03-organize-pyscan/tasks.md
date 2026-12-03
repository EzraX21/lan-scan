# Tasks — organize-pyscan

- [x] 1. 解压附件，审计现有源码、依赖、配置与 Windows 虚拟环境/Git 状态
- [x] 2. 建立 `src/pyscan` 包结构、`__main__.py` 和新的 `pyproject.toml`
- [x] 3. 重构 `config.py`：平台化路径、类型/范围校验、原子写入、旧配置兼容
- [x] 4. 重构 `prober.py` / `scanner.py`：socket 清理、依赖注入、参数校验
- [x] 5. 重构 `cli.py`：修复 `or` 取值问题、新增 `--version`、输出目录处理
- [x] 6. 编写 pytest 测试：配置、探测、扫描调度、CLI 冒烟
- [x] 7. 重写 README 与 .gitignore，生成 `uv.lock`
- [x] 8. 运行测试、CLI 扫描、`uv build` 验证并整理交付物
