"""Try a full-font Brotli window on the transformed WOFF2 payload."""
from io import BytesIO
from pathlib import Path
from struct import pack_into
import brotli
from fontTools.ttLib.woff2 import WOFF2Reader

def optimize(path):
    path=Path(path)
    data=path.read_bytes()
    stream=BytesIO(data)
    reader=WOFF2Reader(stream)
    # This release has no optional metadata or private data blocks. Keep
    # the header, directory and uncompressed table stream exactly as written.
    assert reader.metaOffset==reader.privOffset==0
    start=stream.tell()-reader.totalCompressedSize
    assert 48<start and len(data)-stream.tell() in range(4)
    transformed=reader.transformBuffer.getvalue()
    compressed=brotli.compress(transformed,mode=brotli.MODE_FONT,quality=11,lgwin=24)
    result=bytearray(data[:start])+compressed
    result.extend(bytes(-len(result)%4))
    if len(result)>=len(data):return
    pack_into('>I',result,8,len(result))
    pack_into('>I',result,20,len(compressed))
    assert WOFF2Reader(BytesIO(result)).transformBuffer.getvalue()==transformed
    path.write_bytes(result)
