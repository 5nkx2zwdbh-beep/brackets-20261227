import os
from typing import Optional

INPUT_DIR = "/input"
OUTPUT_DIR = "/output"

IGNORED_BYTES = bytes(b for b in range(256) if b not in b"()[]{}\n")


def _feed_brackets(segment: bytes, stack: bytearray) -> bool:
    for b in segment:
        if b == 40:  # (
            stack.append(41)
        elif b == 91:  # [
            stack.append(93)
        elif b == 123:  # {
            stack.append(125)
        elif not stack or stack.pop() != b:
            stack.clear()
            return False
    return True


def is_balanced(line: bytes) -> bool:
    brackets = line.translate(None, IGNORED_BYTES).replace(b"\n", b"")
    if len(brackets) & 1:
        return False
    stack = bytearray()
    return _feed_brackets(brackets, stack) and not stack


def find_input_file(input_dir: str) -> str:
    entries = sorted(os.listdir(input_dir))
    in_files = [
        name
        for name in entries
        if name.endswith(".in") and os.path.isfile(os.path.join(input_dir, name))
    ]
    if len(in_files) == 1:
        return in_files[0]
    if len(in_files) > 1:
        raise RuntimeError(f"Expected 1 .in file in {input_dir}, found {len(in_files)}")
    files = [
        name for name in entries if os.path.isfile(os.path.join(input_dir, name))
    ]
    if len(files) != 1:
        raise RuntimeError(f"Expected 1 file in {input_dir}, found {len(files)}")
    return files[0]


def process_stream(fin, fout, chunk_size: int = 65536) -> None:
    stack = bytearray()
    valid = True
    saw_data = False
    last_lf = False
    out_buf = []

    def emit(ok: bool) -> None:
        out_buf.append(b"true\n" if ok else b"false\n")
        if len(out_buf) >= 4096:
            fout.write(b"".join(out_buf))
            out_buf.clear()

    while True:
        chunk = fin.read(chunk_size)
        if not chunk:
            break
        saw_data = True
        last_lf = chunk[-1] == 10

        if not valid:
            nl = chunk.find(b"\n")
            if nl == -1:
                continue
            emit(False)
            valid = True
            chunk = chunk[nl + 1 :]
            if not chunk:
                continue

        filtered = chunk.translate(None, IGNORED_BYTES)
        if not filtered:
            continue

        parts = filtered.split(b"\n")
        if len(parts) == 1:
            if not _feed_brackets(parts[0], stack):
                valid = False
            continue

        if parts[0] and not _feed_brackets(parts[0], stack):
            valid = False
        emit(valid and not stack)
        stack.clear()
        valid = True

        for seg in parts[1:-1]:
            if not seg:
                emit(True)
            elif len(seg) & 1:
                emit(False)
            else:
                ok = _feed_brackets(seg, stack) and not stack
                stack.clear()
                emit(ok)

        tail = parts[-1]
        if tail and not _feed_brackets(tail, stack):
            valid = False

    if saw_data and not last_lf:
        emit(valid and not stack)

    if out_buf:
        fout.write(b"".join(out_buf))


def solve(
    input_dir: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> str:
    in_dir = input_dir if input_dir is not None else (os.environ.get("INPUT_DIR") or INPUT_DIR)
    out_dir = output_dir if output_dir is not None else (os.environ.get("OUTPUT_DIR") or OUTPUT_DIR)

    filename = find_input_file(in_dir)
    stem = filename[:-3] if filename.endswith(".in") else os.path.splitext(filename)[0]
    in_path = os.path.join(in_dir, filename)
    out_path = os.path.join(out_dir, stem + ".out")

    os.makedirs(out_dir, exist_ok=True)
    with open(in_path, "rb") as fin, open(out_path, "wb") as fout:
        process_stream(fin, fout)
    return out_path


if __name__ == "__main__":
    solve()
