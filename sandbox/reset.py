"""Reset demo rows and source fixture while preserving module importability."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from database import connect
if __name__=='__main__':
    c=connect()
    for t in ('customers','agents','transactions','issues','messages','audit','approvals','prds','requirements','tickets','feedback','activity'): c.execute('DELETE FROM '+t)
    c.commit()
    from database import seed
    seed(c); print('Sandbox reset.')
    (ROOT/'sandbox'/'collection.py').write_text((ROOT/'sandbox'/'collection.baseline.py').read_text(encoding='utf-8'),encoding='utf-8')
