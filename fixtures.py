"""Fictional, offline integration fixtures only. Never used in live mode."""
import random
from news import validate


def synthetic(day):
    rng = random.Random(day)
    groups = {
        'sports': ('cup', 'defeats', 'coach', 'Falcons Tigers Eagles Lions Sharks Bears Wolves Bulls Hawks Ducks'),
        'entertainment': ('gala', 'honours', 'director', 'Encore Velvet Sunset Mirage Aurora Orbit Signal Winter Voyage Eclipse'),
        'current_affairs': ('summit', 'hosts', 'mayor', 'London Paris Berlin Tokyo Rome Lima Delhi Cairo Pune Boston')
    }
    articles, proposals = [], []
    names = 'Patel Smith Khan Jones Kapoor Sinha Baker Garcia Adams Evans Young Bell King Roy Davis Singh Ford Moore Turner Chen Fisher Clark Costa Lewis'.split()
    rng.shuffle(names)
    for topic, (event, verb, role, words) in groups.items():
        items = rng.sample(words.split(), 6)
        for i, word in enumerate(items):
            other = items[(i+1)%6]
            person = names.pop()
            title = f'{word} {verb} {other} at {event}'
            body = f'{role.title()} {person} announced the {word} schedule.'
            j = len(articles)
            articles.append(dict(title=title, body=body, topic=topic, published_date=day,
                                 url=f'https://example.invalid/{day}/{j}'))
            proposals.extend([dict(story=j, answer=word, clue=f'Who {verb} {other} at the {event}?', evidence=title),
                              dict(story=j, answer=person, clue=f'{role.title()} who announced the {word} schedule', evidence=body)])
    return articles, validate(articles, proposals)
