"""m4-visiterm.md §VA34 RD+W: items-cached.py --writes.
python3 -I items-cached-writes.py BUILD_DIR"""
import pathlib, runpy, sys

sys.argv = [sys.argv[0], sys.argv[1], "--writes"]
runpy.run_path(str(pathlib.Path(__file__).with_name("items-cached.py")), run_name="__main__")
