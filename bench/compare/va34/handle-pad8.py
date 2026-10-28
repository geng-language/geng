"""m4-visiterm.md §VA34 PAD8: handle-pad.py 8. python3 -I handle-pad8.py BUILD_DIR"""
import pathlib, runpy, sys

sys.argv = [sys.argv[0], sys.argv[1], "8"]
runpy.run_path(str(pathlib.Path(__file__).with_name("handle-pad.py")), run_name="__main__")
