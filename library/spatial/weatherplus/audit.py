from pathlib import Path
from runpy import run_path
import sys
check=run_path(str(Path(__file__).resolve().parents[1]/'weather/audit.py'))['check']
if __name__=='__main__':
    if not __debug__:raise RuntimeError('請啟用檢查')
    check(Path(sys.argv[1]))
