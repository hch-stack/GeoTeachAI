"""Generate derived regional subtotals and a Python teaching chart from an IBGE file."""
import json
from pathlib import Path
import sys
import chart


def generate(raw):
    route, = json.loads(Path('api/R3901-links.json').read_text())
    svg, note = json.loads(chart.render(route,raw,{}))  # validates pinned 27-record digest
    totals = {k:[] for k in '12345'}
    for r in json.loads(raw)[0]['resultados'][0]['series']:
        assert r['localidade']['nivel']['id']=='N3'
        totals[r['localidade']['id'][0]].append(int(r['serie']['2022']))
    rows = [[k,len(v),sum(v)] for k,v in totals.items()]
    assert [r[1] for r in rows]==[7,9,4,3,4]
    comparison = json.loads(Path('api/comparison.json').read_text())
    assert sum(r[2] for r in rows)==comparison['IBGE']
    result = dict(card='R3901',year=2022,source=comparison['links'][0],
                  credit='IBGE · Censo Demográfico 2022 · SIDRA 4714 / 93 · GeoTeachAI 彙整',
                  fields=['聯邦單位代碼首位','單位數','常住人口小計（人）'],rows=rows,
                  limit='已核對版本的五組小計，含聯邦區。可加總複核，不能冒稱已讀取 27 筆原始資料或從小計推算州排名。州排名排除聯邦區 53。',
                  python_chart=route['url'],preview='https://hch-stack.github.io/GeoTeachAI/R3901.svg')
    return result,svg


if __name__=='__main__':
    result,svg=generate(Path(sys.argv[1]).read_text())
    Path('api/R3901-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    Path('R3901.svg').write_text(svg)
