import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const MAX_BYTES = 1_048_576;
const SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

const CRC_TABLE = new Uint32Array(256).map((_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});

function crc32(buf: Uint8Array): number {
  let c = 0xffffffff;
  for (const b of buf) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function validatePng(png: Buffer): { width: number; height: number; colorType: number; idatCount: number } {
  if (png.length > MAX_BYTES) throw new Error(`entry.png is ${png.length} bytes (> ${MAX_BYTES})`);
  if (png.length < 8 || SIGNATURE.some((b, i) => png[i] !== b)) throw new Error('bad PNG signature');
  let pos = 8;
  let width = 0;
  let height = 0;
  let index = 0;
  let sawIend = false;
  let idatCount = 0;
  let colorType = 0;
  while (pos < png.length) {
    if (pos + 12 > png.length) throw new Error('truncated chunk header');
    const len = png.readUInt32BE(pos);
    const type = png.toString('latin1', pos + 4, pos + 8);
    const end = pos + 12 + len;
    if (end > png.length) throw new Error(`truncated ${type} chunk`);
    const crc = png.readUInt32BE(pos + 8 + len);
    if (crc32(png.subarray(pos + 4, pos + 8 + len)) !== crc) throw new Error(`CRC mismatch in ${type}`);
    if (index === 0) {
      if (type !== 'IHDR' || len !== 13) throw new Error('first chunk must be IHDR');
      width = png.readUInt32BE(pos + 8);
      height = png.readUInt32BE(pos + 12);
      if (width < 1 || width > 1024 || height < 1 || height > 1024) {
        throw new Error(`dimensions ${width}x${height} outside 1..1024`);
      }
      const bitDepth = png[pos + 16];
      colorType = png[pos + 17];
      const compression = png[pos + 18];
      const filter = png[pos + 19];
      const interlace = png[pos + 20];
      if (bitDepth !== 8) throw new Error(`IHDR bit depth ${bitDepth} (expected 8)`);
      if (colorType !== 2 && colorType !== 6) throw new Error(`IHDR color type ${colorType} (expected 2 or 6)`);
      if (compression !== 0) throw new Error(`IHDR compression method ${compression} (expected 0)`);
      if (filter !== 0) throw new Error(`IHDR filter method ${filter} (expected 0)`);
      if (interlace !== 0) throw new Error(`IHDR interlace method ${interlace} (expected 0)`);
    } else if (type === 'IHDR') {
      throw new Error('duplicate IHDR chunk');
    }
    if (type === 'IDAT') idatCount++;
    index++;
    pos = end;
    if (type === 'IEND') {
      sawIend = true;
      break;
    }
  }
  if (!sawIend) throw new Error('missing IEND');
  if (idatCount === 0) throw new Error('no IDAT chunk before IEND');
  if (pos !== png.length) throw new Error('trailing bytes after IEND');
  return { width, height, colorType, idatCount };
}

const chunkSummary = (info: { colorType: number; idatCount: number }): string =>
  `colorType=${info.colorType} idat=${info.idatCount}`;

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
if (args.includes('--help') || args.includes('-h')) {
  console.log('usage: node main.ts [--check] [--help]\n  --check  validate entry.png without copying\n  --help   show this help');
  process.exit(0);
}
const png = readFileSync(join(here, 'entry.png'));
const info = validatePng(png);
const { width, height } = info;
const summary = chunkSummary(info);
const sha256 = (buf: Buffer): string => createHash('sha256').update(buf).digest('hex');
const sha = sha256(png);
if (args.includes('--check')) {
  console.log(`entry.png ${png.length} bytes ${width}x${height} ${summary} sha256=${sha} ok (check only)`);
} else {
  const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
  mkdirSync(outDir, { recursive: true });
  const outPath = join(outDir, 'entry.png');
  writeFileSync(outPath, png);
  const written = readFileSync(outPath);
  const writtenSha = sha256(written);
  if (writtenSha !== sha || !written.equals(png)) {
    throw new Error(`copy verification failed: source sha256=${sha}, destination sha256=${writtenSha}`);
  }
  console.log(`entry.png ${png.length} bytes ${width}x${height} ${summary} sha256=${sha} -> ${outPath}`);
}
