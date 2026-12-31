"""Connected construction by bounded randomized backtracking."""
import random
from collections import Counter

N = 9


def extend(board, answer, row, col, vertical):
    dr, dc = int(vertical), int(not vertical)
    end = (row + dr*len(answer), col + dc*len(answer))
    if min(row, col) < 0 or max(end) > N or end in board or (row-dr, col-dc) in board:
        return
    new = board.copy()
    for i, letter in enumerate(answer):
        y, x = row+i*dr, col+i*dc
        if (y, x) in board:
            if board[y, x] != letter or (y-dr, x-dc) in board or (y+dr, x+dc) in board:
                return
        elif (y-dc, x-dr) in board or (y+dc, x+dr) in board:
            return
        new[y, x] = letter
    return new


def layouts(pool, seed, count=240):
    rng = random.Random(seed)
    by_letter = {}
    for i, item in enumerate(pool):
        for pos, char in enumerate(item['answer']):
            by_letter.setdefault(char, []).append((i, pos))
    found = set()
    for _ in range(count * 5):
        if len(found) >= count:
            break
        budget = 60

        def search(board, placed, used, sources, topics):
            nonlocal budget
            if len(placed) == 8:
                if len(topics) >= 3:
                    return placed
                return
            budget -= 1
            cells = list(board)
            rng.shuffle(cells)
            for y, x in cells:
                options = by_letter[board[y, x]][:]
                rng.shuffle(options)
                vertical = (y, x-1) in board or (y, x+1) in board
                for i, k in options:
                    if budget <= 0:
                        return
                    w = pool[i]
                    a, s, t = w['answer'], w['source']['url'], w['topic']
                    if a in used or s in sources or topics[t] >= 4:
                        continue
                    row, col = (y-k, x) if vertical else (y, x-k)
                    new = extend(board, a, row, col, vertical)
                    if new:
                        result = search(new, placed+[(i, row, col, vertical)],
                                        used|{a}, sources|{s}, topics+Counter([t]))
                        if result:
                            return result

        i = rng.randrange(len(pool))
        w = pool[i]
        a = w['answer']
        r, c = rng.randrange(1, 8), rng.randrange(10-len(a))
        result = search(extend({}, a, r, c, False), [(i, r, c, False)], {a},
                        {w['source']['url']}, Counter([w['topic']]))
        if result:
            key = tuple(sorted(i for i, *_ in result))
            if key not in found:
                found.add(key)
                yield result


def render(pool, layout, day, name):
    board, numbers, words = {}, {}, []
    for i, r, c, v in sorted(layout, key=lambda p: p[1:]):
        item = pool[i]
        board = extend(board, item['answer'], r, c, v)
        number = numbers.setdefault((r, c), len(numbers)+1)
        words.append(dict(item, id=str(number)+('D' if v else 'A'),
                          row=r+1, col=c+1, direction='down' if v else 'across'))
    grid = [''.join(board.get((r, c), '#') for c in range(N)) for r in range(N)]
    return dict(puzzle_id=name, news_date=day, grid=grid, words=words, plays=[])
