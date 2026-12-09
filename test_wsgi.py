import json
from pathlib import Path
from urllib.parse import parse_qs

SAMPLE = Path(__file__).resolve().parent / 'static' / 'sample.html'
DOCUMENT_SIZE = 4096


def application(environ, start_response):
    if environ['PATH_INFO'] == '/sample.html':
        body = SAMPLE.read_bytes()
        content_type = 'text/html; charset=utf-8'
    else:
        get_params = parse_qs(environ.get('QUERY_STRING', ''), keep_blank_values=True)
        post_params = {}

        if environ['REQUEST_METHOD'] == 'POST':
            size = int(environ.get('CONTENT_LENGTH') or 0)
            raw_body = environ['wsgi.input'].read(size).decode('utf-8')
            post_params = parse_qs(raw_body, keep_blank_values=True)

        data = {'GET': get_params, 'POST': post_params}
        body = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
        body = body.ljust(DOCUMENT_SIZE, b' ')
        content_type = 'application/json; charset=utf-8'

    start_response('200 OK', [
        ('Content-Type', content_type),
        ('Content-Length', str(len(body))),
    ])
    return [body]