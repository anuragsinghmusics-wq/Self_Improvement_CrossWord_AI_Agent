"""Referee, creator policy and feedback. Only training calls update()."""
import re
from collections import Counter
from check_puzzle import LIMIT, check
from grid import render
from player import choose, read, tokens


def play(puzzle, articles, who):
    memory = read(articles, who)
    pending = {w['id']: w for w in puzzle['words']}
    known, attempts = {}, []
    streak = solved = 0

    def cells(w):
        down = w['direction'] == 'down'
        return [(w['row']+i*down, w['col']+i*(not down)) for i in range(len(w['answer']))]

    while pending and streak < LIMIT[who]:
        tasks = [(k, w['clue'], ''.join(known.get(c, '.') for c in cells(w)))
                 for k, w in pending.items()]
        key, guess = choose(memory, tasks)
        attempts.append(dict(word=key, guess=guess))
        target = pending.pop(key)
        if guess == target['answer']:
            known.update(zip(cells(target), guess))
            solved += 1
            streak = 0
        else:
            streak += 1
    return dict(persona=who, attempts=attempts, gave_up=streak == LIMIT[who], words_solved=solved)


def bucket(word, who):
    title = word['source']['title']
    terms = {t.upper() for t in tokens(title)}
    if word['answer'] not in terms:
        return 'detail:inside' if who == word['topic']+'_fan' else 'detail:outside'
    overlap = len(terms & {t.upper() for t in tokens(word['clue'])})
    return 'headline:direct' if overlap >= 2 else 'headline:indirect'


def probability(state, key):
    hits, trials = state.get(key, [0, 0])
    return (hits+2)/(trials+4)


def distance(n):
    return max(5-n, n-6, 0)


def select(pool, options, state):
    rates = [{who: probability(state, bucket(w, who)) for who in LIMIT} for w in pool]

    def loss(layout):
        indices = [i for i, *_ in layout]
        counts = Counter(pool[i]['topic'] for i in indices)
        imbalance = sum((n-8/3)**2 for n in counts.values())
        error = [(sum(rates[i][who] for i in indices)-5.5)**2 for who in LIMIT]
        length = sum(len(pool[i]['answer']) for i in indices)
        return sum(error)+max(error)+0.08*imbalance-0.012*length

    return min(options, key=loss)


def evaluate(day, name, articles, pool, options, state):
    puzzle = render(pool, select(pool, options, state), day, name)
    puzzle['plays'] = [play(puzzle, articles, who) for who in LIMIT]
    errors = check(puzzle)
    if errors:
        raise ValueError(errors)
    return puzzle


def scores(puzzle):
    return {p['persona']: p['words_solved'] for p in puzzle['plays']}


def update(state, puzzle):
    changes = {}
    for p in puzzle['plays']:
        guesses = {a['word']: a['guess'] for a in p['attempts']}
        for w in puzzle['words']:
            key = bucket(w, p['persona'])
            if key not in changes:
                changes[key] = dict(before=round(probability(state, key), 3), hits=0, unseen=0, trials=0)
            row = changes[key]
            hit = int(guesses.get(w['id']) == w['answer'])
            row['hits'] += hit
            row['unseen'] += int(w['id'] not in guesses)
            row['trials'] += 1
            counts = state.setdefault(key, [0, 0])
            counts[0] += hit
            counts[1] += 1
            row['after'] = round(probability(state, key), 3)
    return changes
