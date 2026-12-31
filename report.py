"""Build a print-ready one-page retrospective from a completed experiment."""
import sys
from pathlib import Path
from news import load
from experiment import probability


def write_report(folder):
    data = load(folder/'evaluation.json')
    log = load(folder/'improvement_log.json')
    state = load(folder/'frozen_policy.json')
    baseline = data['summary']['held_out']['baseline']
    learned = data['summary']['held_out']['scores']
    change = baseline['mean_distance'] - learned['mean_distance']
    verdict = 'reduced' if change > 0 else 'increased' if change < 0 else 'left unchanged'
    labels = {'headline:direct':'Direct headline', 'headline:indirect':'Indirect headline',
              'detail:inside':'Detail in specialty', 'detail:outside':'Other detail'}
    rates = ''.join(f'<tr><td>{labels[k]}</td><td>{h}/{n}</td><td>{probability(state,k):.0%}</td></tr>'
                    for k,(h,n) in sorted(state.items()))
    def line(values):
        return ' / '.join(str(n) for n in values.values())
    rows = ''.join(f"<tr><td>{r['day']}</td><td>{line(r['baseline'])}</td><td>{line(r['scores'])}</td></tr>"
                   for r in data['held_out'])
    banner = 'FICTIONAL DEMO � ' if folder.name == 'demo' else ''
    html = f"""<!doctype html><meta charset="utf-8"><title>Crossword experiment | Anurag Kumar</title>
<style>
@page {{size:A4;margin:16mm}} body {{max-width:700px;margin:30px auto;color:#142a39;font:15px/1.38 Arial}}
header {{color:#136354;font-weight:bold;letter-spacing:1px;border-top:6px solid;padding-top:12px}}
h1 {{font: bold 32px Georgia;margin:12px 0}} h2 {{font-size:17px;margin:15px 0 4px;color:#136354}}
p {{margin:5px 0 9px}} section {{display:flex;gap:22px}} table {{width:50%;border-collapse:collapse;font-size:13px}}
td,th {{text-align:left;border-bottom:1px solid #c8d8d9;padding:6px 3px}} th {{background:#e8f3ef}}
@media print {{body {{margin:0;font-size:10.5pt}}}}
</style>
<header>{banner}DUBDUB &nbsp; / &nbsp; ANURAG KUMAR</header>
<h1>Can a crossword learn when to stop helping?</h1>
<p>Five training days, {log[0]['day']} through {log[-1]['day']}. Three new days with the
creator frozen. The goal was five or six solves per reader, so an eight is also a miss.</p>
<h2>What changed</h2>
<p>Each clue starts with a 50% solve estimate. After every round I count correct answers
and opportunities, including clues lost to an early exit. Two prior hits and two prior misses
keep small samples from dominating. The creator ranks legal grids by how close each reader's
predicted total is to 5.5, giving extra weight to the worst deviation.</p>
<section><table><tr><th>Training group</th><th>Hits</th><th>Estimate</th></tr>{rates}</table>
<table><tr><th>Held out</th><th>Initial</th><th>Learned</th></tr>{rows}</table></section>
<p><small>Scores in sports, entertainment, current affairs order. Direct clues share at least two
content terms with the headline.</small></p>
<h2>Did it improve?</h2>
<p>The learned policy {verdict} the mean distance from the target band
({baseline['mean_distance']:.3f} to {learned['mean_distance']:.3f} words).
In-band plays went from {baseline['in_band']}/9 to {learned['in_band']}/9.
Both policies saw identical story pools and candidate grids. Three days give a small paired
comparison, and readers sharing a puzzle are correlated.</p>
<h2>Design choices</h2>
<p>For live news, Gemini proposes clues with evidence spans. Python checks the answer against
the source and backtracks over legal crossings. I rejected free-form grid generation because a
single accidental run invalidates a puzzle. I kept the player deterministic because changing its
prompt or sampling would make score changes harder to attribute.</p>
<h2>Where the simulation breaks</h2>
<p>Each reader ranks visible passages by distinctive word overlap, checks crossing letters and
tries the most confident clue first. It misses synonyms, lacks a human's prior knowledge and
never retries. Early exits mix clue difficulty with ordering. A useful next test would compare
first guesses and abandonment against human play on the same grids.</p>"""
    (folder/'one_page.html').write_text(html, encoding='utf8')


if __name__ == '__main__':
    write_report(Path(sys.argv[1]))
