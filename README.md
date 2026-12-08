# Lossless Image Compression

A reconstructed implementation of the Smart India Hackathon 2023 (PS SH1000) project concept: a hybrid PNG/QOI-inspired codec that exploits horizontal and vertical pixel redundancy and Huffman-encodes a separate operation-tag stream.

## Project provenance

The 2023 presentation, *SIH2023 - Lossless Image Compression*, credits Achari Magesh, Ashwin, Dhanush, Fateen, Hariharan and Harshavardhan (Coimbatore Institute of Technology). Slides 8–9 specify vertical adjacent-pixel similarity, separate Huffman-coded tags, and a two-stream compression/decompression architecture. This repository is a newly reconstructed implementation of that design, not recovered 2023 source code. The presentation does not specify exact opcodes or a binary format; LIC1, the predictors, cache, fallback, checksum and CLI are new implementation choices. No upstream code has been copied.

## Features

- Exact recovery of decoded 8-bit grayscale, RGB and RGBA pixels.
- Horizontal and vertical prediction, compact channel deltas, repeated-pixel runs and a 64-entry pixel cache.
- Huffman coding of operation tags independently from pixel payload.
- Uncompressed pixel fallback when the encoded payload is not smaller than the raw pixels.
- CRC32 checks for accidental corruption of payload and reconstructed pixels.
- PNG and optional QOI benchmarking, including timing and exact pixel comparison.

## Architecture

```mermaid
flowchart TD
    A[Input image] --> B[Pixel predictor and encoder]
    B --> C[Operation tags]
    B --> D[Pixel payload]
    C --> E[Huffman encoder]
    E --> F[LIC1 container]
    D --> F
    F --> G[Split streams]
    G --> H[Huffman decoder]
    G --> I[Pixel reconstruction]
    H --> I
    I --> J[Restored PNG]
```

## Setup (Python 3.10+)

```sh
python -m venv .venv
```

Windows CMD: `.venv\Scripts\activate.bat`  
Linux/macOS: `source .venv/bin/activate`

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Usage

```sh
python main.py compress input.png image.lic
python main.py decompress image.lic restored.png
python main.py verify input.png restored.png
python benchmark.py input.png
```

Use an 8-bit single-frame L, RGB or RGBA input. Output is PNG regardless of the chosen output filename. The benchmark measures actual encoded sizes, not an estimated compression ratio. The CLI reports ratio relative to raw pixel bytes, not the original encoded file size. QOI comparison is skipped when unsupported by Pillow or the image mode.

## LIC1 binary format

All header integers are unsigned big-endian. Header: four-byte magic `LIC1`, width (u32), height (u32), channels (u8), raw flag (u8), tag count (u32), tag-stream byte count (u32), payload byte count (u32), raw-pixel CRC32 (u32), combined-stream CRC32 (u32). In compressed mode the tag stream begins with seven u32 symbol frequencies; deterministic Huffman tree construction uses ascending symbol order and insertion-order tie breaking. Codes are packed MSB first and zero padded. A single-symbol tree uses code 0. The data stream follows the tag stream. Raw mode has zero tags and zero tag bytes, with raw pixels as data.

| Tag | Meaning | Data |
|---|---|---|
| 0 | Literal pixel | 1, 3 or 4 channel bytes |
| 1 | Same as left pixel | None |
| 2 | Same as pixel above | None |
| 3 | Cached pixel | One index byte |
| 4 | Small delta from left | One byte, 2 bits per channel |
| 5 | Small delta from above | One byte, 2 bits per channel |
| 6 | Repeat left pixel | One run-length byte (2–255) |

Pixels are traversed in row-major order. Left references and runs never cross row boundaries; above references are unavailable in the first row. Delta channels store values from -2 to +1 biased by 2, starting with the least significant bits. Cache slot is `sum((2*i+3)*channel[i]) % 64`; the slot is updated for every reconstructed pixel (a run repeats an identical update).

## Limitations

Losslessness refers to pixel samples, dimensions and supported color mode, not exact recovery of the original PNG/JPEG file, metadata, EXIF orientation, ICC profiles or animation. JPEG input cannot recover detail lost before compression. Palette and high-bit-depth images are rejected rather than silently converted. LIC1 is an experimental format, not compatible with PNG or QOI decoders. Compression is content-dependent; the raw fallback limits payload expansion but the header adds overhead. Python implementation favors clarity over speed; no claim of outperforming PNG or QOI is made. In-memory implementation caps images at 25 million pixels and may use substantial RAM. CRC32 is not cryptographic authentication. No upload service or GUI is implemented.

## References

- SIH 2023 team presentation, Lossless Image Compression, PS SH1000.
- QOI format: https://qoiformat.org/
- PNG specification: https://www.w3.org/TR/png/
- D. A. Huffman, *A Method for the Construction of Minimum-Redundancy Codes*, 1952.
