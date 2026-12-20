"""Bounded API input. No filenames, parser diagnostics or text in public errors."""

import csv
import json
import logging
from io import StringIO

from python_multipart.multipart import MultipartParser, parse_options_header

from reviewsense.data import decoded_text
from reviewsense.model import validate_reviews
from reviewsense.report import UNSUPPORTED

MAX_FILE = 5 * 1024 * 1024


class Rejected(Exception):
    def __init__(self, status, code, row=None):
        self.status = status
        self.error = {"code": code, "message": code.replace("_", " ").capitalize()}
        if row is not None:
            self.error["row"] = row


def _check(text, row=None):
    if (
        not isinstance(text, str)
        or len(text) > 5000
        or UNSUPPORTED.search(text)
        or not any(c.isalpha() for c in decoded_text(text))
    ):
        raise Rejected(422, "invalid_review", row)
    try:
        validate_reviews([text])
    except ValueError:
        raise Rejected(422, "invalid_review", row) from None


def single(body):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise Rejected(400, "invalid_json")
        return result

    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=unique)
    except ValueError, RecursionError:
        raise Rejected(400, "invalid_json") from None
    if not isinstance(data, dict) or data.keys() != {"review"}:
        raise Rejected(422, "invalid_review")
    _check(data["review"])
    return data["review"]


def _file(body, content_type):
    # Parse one bounded buffer. No spooled files or filename-based decisions.
    boundary = parse_options_header(content_type)[1].get(b"boundary")
    if not boundary or len(boundary) > 70:
        raise Rejected(400, "invalid_multipart")
    headers = {}
    content = bytearray()
    complete = False
    name = b""

    def field(data, start, end):
        nonlocal name
        name = data[start:end].lower()
        if name in headers:
            raise Rejected(400, "invalid_multipart")
        headers[name] = b""

    def value(data, start, end):
        headers[name] += data[start:end]

    def check_headers():
        disposition, params = parse_options_header(headers.get(b"content-disposition"))
        if disposition != b"form-data" or params.get(b"name") != b"file" or b"filename" not in params:
            raise Rejected(422, "expected_file")

    def append(data, start, end):
        if len(content) + end - start > MAX_FILE:
            raise Rejected(413, "file_too_large")
        content.extend(data[start:end])

    def begin():
        if headers:
            raise Rejected(422, "expected_file")

    def finish():
        nonlocal complete
        complete = True

    parser = MultipartParser(
        boundary,
        {
            "on_part_begin": begin,
            "on_header_field": field,
            "on_header_value": value,
            "on_headers_finished": check_headers,
            "on_part_data": append,
            "on_end": finish,
        },
        max_header_count=8,
        max_header_size=4096,
    )
    parser.logger = logging.Logger("multipart", level=logging.CRITICAL + 1)
    parser.write(body)
    if not complete or not headers:
        raise Rejected(400, "invalid_multipart")
    return content


def batch(body, content_type):
    try:
        content = _file(body, content_type)
    except ValueError:
        raise Rejected(400, "invalid_multipart") from None
    try:
        rows = csv.reader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        header = next(rows, [])
        if len(header) > 64 or len(set(header)) != len(header) or "review" not in header:
            raise Rejected(422, "invalid_header")
        column = header.index("review")
        reviews = []
        for i, row in enumerate(rows, 1):
            if i > 5000:
                raise Rejected(422, "too_many_rows")
            if len(row) != len(header):
                raise Rejected(422, "invalid_width", i)
            _check(row[column], i)
            reviews.append(row[column])
    except UnicodeError, csv.Error:
        raise Rejected(400, "invalid_csv") from None
    if not reviews:
        raise Rejected(422, "empty_batch")
    return reviews
