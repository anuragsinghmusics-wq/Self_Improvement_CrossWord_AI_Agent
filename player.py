"""Immutable retrieval player. No puzzle object or creator metadata enters here."""
import math
import re
from collections import Counter

STOP = set('the and with from that this for was are has had who what which where when how its his her their after before into out over under about says said not will have why new first also but can more than one these they may been were she him you now'.upper().split())


def tokens(text):
    return [t for t in re.findall(r"[A-Za-z0-9]+", text) if t.upper() not in STOP and len(t)>1]


def read(articles, persona):
    passages = []
    for article in articles:
        parts = [article['title']]
        if persona == article['topic']+'_fan':
            parts.extend(re.split(r'(?<=[.!?])\s+|\n+', article['body']))
        for i, part in enumerate(parts):
            words = tokens(part)
            passages.append((words, {w.upper() for w in words}, i == 0))
    df = Counter(w for _, terms, _ in passages for w in terms)
    return passages, {w: math.log((len(passages)+1)/n) for w, n in df.items()}


def choose(memory, tasks):
    passages, idf = memory
    choices = []
    for key, clue, mask in tasks:
        query = {t.upper() for t in tokens(clue)}
        candidates = Counter()
        pattern = re.compile(mask)
        for words, terms, headline in passages:
            shared = terms & query
            if not shared:
                continue
            relevance = sum(idf[t] for t in shared)/(1+len(terms)/24)
            for token in words:
                guess = token.upper()
                if guess in query or not pattern.fullmatch(guess):
                    continue
                score = relevance * (1.4 if headline else 1) * (1.25 if token[0].isupper() else 1)
                candidates[guess] = max(candidates[guess], score)
        top = candidates.most_common(2)
        confidence = top[0][1] - (0.65*top[1][1] if len(top)>1 else 0) if top else 0
        choices.append((confidence, key, top[0][0] if top else ''))
    return max(choices)[1:]
