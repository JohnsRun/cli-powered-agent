
Check whether Python 3.10+ and the packages in requirements.txt are installed:

```powershell
python -c "import sys; print(sys.version); assert sys.version_info >= (3, 10), 'Python 3.10+ required'"
python -m pip install --dry-run --no-index -r requirements.txt
python -m pip check
```

If Python is missing, ask for my approval before installing it. 

```sh
winget install -e --id Python.Python.3.14
```

Create a project-local virtual environment and install any missing packages from requirements.txt. Then run a smoke test for both agent scripts and report the results.