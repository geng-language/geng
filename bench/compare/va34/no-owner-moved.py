"""m4-visiterm.md §VA34 RG: no-owner.py --moved. python3 -I no-owner-moved.py BUILD_DIR"""
import pathlib, runpy, sys

sys.argv = [sys.argv[0], sys.argv[1], "--moved"]
runpy.run_path(str(pathlib.Path(__file__).with_name("no-owner.py")), run_name="__main__")
