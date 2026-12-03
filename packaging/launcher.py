"""PyInstaller 打包入口。

PyInstaller 需要一个具体的脚本文件作为入口，直接指向包内模块会把模块当主脚本。
这里保持极薄，只调用 ``pyscan._entry.main``。
"""

from pyscan._entry import main

if __name__ == "__main__":
    main()
