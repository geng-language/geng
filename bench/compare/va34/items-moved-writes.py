"""m4-visiterm.md §VA34 RF+W: items-moved.py --writes.
python3 -I items-moved-writes.py BUILD_DIR"""
import pathlib, runpy, sys

sys.argv = [sys.argv[0], sys.argv[1], "--writes"]
runpy.run_path(str(pathlib.Path(__file__).with_name("items-moved.py")), run_name="__main__")
