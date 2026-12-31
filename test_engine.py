import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from unittest.mock import patch

from bs4 import BeautifulSoup
from check_puzzle import LIMIT, check
from experiment import evaluate, play, probability, update
from fixtures import synthetic
from grid import layouts
from main import split
from news import collect, extract, validate, save
from player import read, choose


class EngineTest(unittest.TestCase):
    def test_sparse_archive_resumes_and_paginates(self):
        day = '2026-12-25'
        root = 'https://indianexpress.com/'
        archive = root+'archive/2026/12/25/'
        def links(section, n):
            return ''.join(f'<a href="/article/{section}/story-{i}/">x</a>' for i in range(n))
        def fetch(url):
            if url == archive:
                markup = links('india', 4)+links('sports', 3)
            elif url == archive+'page/2/':
                markup = links('india', 5)+links('sports', 5)+links('entertainment', 3)
            elif url == archive+'page/3/':
                markup = links('entertainment', 5)
            else:
                self.assertIn('/article/', url)
                markup = ('<meta property="article:published_time" content="2026-12-25T12:00:00+05:30">'
                          '<h1>Test</h1><div class="story_details"><p>'+'news '*130+'</p></div>')
            return BeautifulSoup(markup, 'html.parser')
        with TemporaryDirectory() as tmp, patch('news.time.sleep'), patch('news.html', side_effect=fetch) as get:
            path = Path(tmp)/'partial.json'
            first = root+'article/india/story-0/'
            save(path, [extract(fetch(first), first, 'current_affairs', day)])
            articles = collect(day, path)
            self.assertEqual(len({a['url'] for a in articles}), 15)
            self.assertEqual(get.call_count, 17)
            self.assertEqual(sum(a['topic']=='entertainment' for a in articles), 5)

    @classmethod
    def setUpClass(cls):
        cls.day = '2025-01-01'
        cls.news, cls.pool = synthetic(cls.day)
        cls.options = list(layouts(cls.pool, cls.day, 12))
        cls.puzzle = evaluate(cls.day, 'test', cls.news, cls.pool, cls.options, {})

    def test_disjoint(self):
        train, test = split(date(2027, 1, 1))
        self.assertEqual(len(set(train+test)), 8)
        self.assertEqual(test, ['2026-12-29', '2026-12-30', '2026-12-31'])

    def test_grid(self):
        self.assertFalse(check(self.puzzle))
        self.assertEqual(len({w['source']['url'] for w in self.puzzle['words']}), 8)

    def test_memory(self):
        articles = [dict(topic='sports', title='Final today', body='Striker Ramos returns.')]
        for persona in LIMIT:
            memory = read(articles, persona)
            guess = choose(memory, [('1A','Striker returns','R....')])[1]
            self.assertEqual(guess, 'RAMOS' if persona=='sports_fan' else '')
            self.assertEqual(choose(memory, [('1A','Striker returns','Z....')])[1], '')

    def test_limits_and_blind_input(self):
        def blank(memory, tasks):
            for key, clue, mask in tasks:
                self.assertEqual(set(mask), {'.'})
            return tasks[0][0], ''
        with patch('experiment.choose', blank):
            for persona, limit in LIMIT.items():
                p = play(self.puzzle, self.news, persona)
                self.assertTrue(p['gave_up'])
                self.assertEqual(len(p['attempts']), limit)
                self.assertEqual(p['words_solved'], 0)

    def test_reset(self):
        words = self.puzzle['words']
        guesses = [(w['id'], w['answer'] if i==2 else '') for i,w in enumerate(words)]
        with patch('experiment.choose', side_effect=guesses):
            p = play(self.puzzle, self.news, 'sports_fan')
            self.assertEqual(len(p['attempts']), 6)
            self.assertEqual(p['words_solved'], 1)

    def test_frozen(self):
        state = {}
        changes = update(state, self.puzzle)
        self.assertEqual(sum(x['trials'] for x in changes.values()), 24)
        self.assertTrue(any(probability(state,k) != 0.5 for k in changes))
        before = copy.deepcopy(state)
        args = (self.day, 'held', self.news, self.pool, self.options, state)
        self.assertEqual(evaluate(*args), evaluate(*args))
        self.assertEqual(state, before)

    def test_evidence(self):
        title = self.news[0]['title']
        item = dict(story=0, answer=title.split()[0], clue='Name this winning team today', evidence=title)
        self.assertEqual(len(validate(self.news, [item,item])), 1)
        for bad in [dict(answer='VADER'), dict(clue=title), dict(evidence='invented')]:
            self.assertFalse(validate(self.news, [item|bad]))

    def test_timestamp(self):
        page = BeautifulSoup('<meta property="article:published_time" content="2026-12-23T21:00:00Z">'
                             '<h1>Title</h1><div class="story_details"><p>'+'news '*130+'</p></div>', 'html.parser')
        self.assertIsNone(extract(page, 'url', 'sports', '2026-12-23'))
        self.assertIsNotNone(extract(page, 'url', 'sports', '2026-12-24'))
