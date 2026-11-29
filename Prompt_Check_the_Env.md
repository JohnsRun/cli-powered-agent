
检查是否已安装 Python 3.10+：

```powershell
python -c "import sys; print(sys.version); assert sys.version_info >= (3, 10), 'Python 3.10+ required'"
```

如果缺少 Python，请先征得我的批准再进行安装。Win10环境默认安装语句为

```sh
winget install -e --id Python.Python.3.14
```

在项目目录中创建本地虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

最后使用虚拟环境运行 `smoke_test.py` 的冒烟测试，并报告测试结果（如果测试已准备就绪）：

```powershell
.\.venv\Scripts\python.exe smoke_test.py
```