# Вектор длины 5 по адресу 100, поэлементный bswap in-place
acc = 4660        # 0x00001234
mem[100] = acc
acc = 255         # 0x000000FF
mem[101] = acc
acc = 32767       # 0x00007FFF
mem[102] = acc
acc = 1           # 0x00000001
mem[103] = acc
acc = 11068       # 0x00002B3C
mem[104] = acc
# Поэлементный bswap: база acc=100, B=100+i, C=i
acc = 100
mem[acc + 0] = bswap(mem[100])
mem[acc + 1] = bswap(mem[101])
mem[acc + 2] = bswap(mem[102])
mem[acc + 3] = bswap(mem[103])
mem[acc + 4] = bswap(mem[104])