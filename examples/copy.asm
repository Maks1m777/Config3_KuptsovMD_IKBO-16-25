# Копирование массива [11, 22, 33, 44, 55] с адреса 100 на адрес 200
# Инициализация исходного массива
acc = 11
mem[100] = acc
acc = 22
mem[101] = acc
acc = 33
mem[102] = acc
acc = 44
mem[103] = acc
acc = 55
mem[104] = acc
# Копирование: база в acc, чтение со смещением, запись по абсолютному адресу
acc = 100
acc = mem[acc + 0]
mem[200] = acc
acc = 100
acc = mem[acc + 1]
mem[201] = acc
acc = 100
acc = mem[acc + 2]
mem[202] = acc
acc = 100
acc = mem[acc + 3]
mem[203] = acc
acc = 100
acc = mem[acc + 4]
mem[204] = acc