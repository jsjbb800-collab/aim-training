from agent import run
from contextlib import redirect_stdout
import io
for text,expected in [('trang không chậm','UNKNOWN'),('không chậm nhưng logo méo','UI'),('trang chậm','PERF'),('không lưu được','FUNC')]:
    output=io.StringIO()
    with redirect_stdout(output):
        run('Phân loại lỗi: '+text)
    last=output.getvalue().splitlines()[-1]
    print(text, expected, last, 'PASS' if expected in last else 'FAIL')
