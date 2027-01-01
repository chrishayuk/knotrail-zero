def flips(b, c, i):
    if b[i] != ".":
        return []
    result = []
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            x, y = i % 8 + dx, i // 8 + dy
            ray = []
            while 0 <= x < 8 and 0 <= y < 8:
                j = x + y * 8
                if b[j] == ".":
                    break
                if b[j] == c:
                    result.extend(ray)
                    break
                ray.append(j)
                x += dx
                y += dy
    return result
