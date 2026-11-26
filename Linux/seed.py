"""Create a small FAT16 NoCloud seed disk using only the standard library."""
import struct
from pathlib import Path

def make_seed(destination, files):
    sector = 512
    total, fat_len, root_count = 8192, 32, 512
    fat_start = sector
    root_start = sector * (1 + 2 * fat_len)
    data_start = root_start + 32 * root_count
    disk = bytearray(total * sector)
    disk[:11] = b'\xeb\x3c\x90PIATSIM '
    struct.pack_into('<HBHBHHBHHHII', disk, 11, sector, 1, 1, 2, root_count, total, 0xf8, fat_len, 32, 64, 0, 0)
    struct.pack_into('<BBBI11s8s', disk, 36, 0x80, 0, 0x29, 0x50494c42, b'CIDATA     ', b'FAT16   ')
    disk[510:512] = b'\x55\xaa'
    struct.pack_into('<HH', disk, fat_start, 0xfff8, 0xffff)
    disk[root_start:root_start+12] = b'CIDATA     \x08'
    entry, cluster = 1, 2
    for name, content in files.items():
        alias = (name[:6].upper() + '~1').encode().ljust(11)
        checksum = 0
        for byte in alias:
            checksum = (((checksum & 1) << 7) + (checksum >> 1) + byte) & 255
        chars = [ord(ch) for ch in name] + [0]
        chunks = (len(chars)+12)//13
        chars.extend([0xffff] * (13*chunks-len(chars)))
        pos = root_start+32*entry
        for sequence in range(chunks,0,-1):
            disk[pos] = sequence | (0x40 if sequence==chunks else 0)
            disk[pos+11:pos+14] = bytes([15,0,checksum])
            units = chars[13*(sequence-1):13*sequence]
            for offset, char in zip([1,3,5,7,9,14,16,18,20,22,24,28,30],units):
                struct.pack_into('<H',disk,pos+offset,char)
            pos += 32
        disk[pos:pos+11] = alias
        disk[pos+11] = 0x20
        struct.pack_into('<HI',disk,pos+26,cluster,len(content))
        count = max(1,(len(content)+sector-1)//sector)
        offset = data_start+(cluster-2)*sector
        if offset+count*sector>len(disk):
            raise ValueError('Seed file too large')
        disk[offset:offset+len(content)] = content
        for n in range(cluster,cluster+count):
            struct.pack_into('<H',disk,fat_start+2*n,0xffff if n==cluster+count-1 else n+1)
        entry += 1+chunks
        cluster += count
    disk[fat_start+fat_len*sector:fat_start+2*fat_len*sector] = disk[fat_start:fat_start+fat_len*sector]
    Path(destination).write_bytes(disk)
