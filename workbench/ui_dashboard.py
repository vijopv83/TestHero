"""Private HTML heatmap with textual statuses and no external assets."""
from collections import defaultdict
from html import escape

def heatmap(data):
    from ui_audit import aggregate
    groups=defaultdict(list)
    for row in data['instances']:groups[row['screen_id'],row['check_id'].rsplit('-',1)[0]].append(row['status'])
    screens=sorted({s for s,_ in groups});cats=sorted({c for _,c in groups});e=lambda s:escape(str(s));status_class={'Pass':'ok','Fail':'fail','Partial':'partial'}
    rows=''
    for screen in screens:
        cells=''
        for cat in cats:
            vals=groups.get((screen,cat),[]);st=aggregate(vals) if vals else 'Not in scope';cells+=f'<td class="{status_class.get(st,"pending")}">{e(st)} ({len(vals)})</td>'
        rows+=f'<tr><th scope="row">{e(screen)}</th>{cells}</tr>'
    headers=''.join(f'<th scope="col">{e(c)}</th>' for c in cats)
    history=''.join('<tr>'+''.join(f'<td>{e(x)}</td>' for x in (r['build'],r['score'],r['coverage'],r['verdict'],r['score_delta'] if r['comparable_to_previous'] else 'Not comparable'))+'</tr>' for r in data.get('history',[]))
    return f'''<section><h2>Screen quality heatmap</h2><p>Text status and instance count; unresolved instances never count as passing. This matrix is limited to the planned audit.</p><style>.heatmap .ok{{background:#d9f5e2;color:#12542e}}.heatmap .fail{{background:#fee0e0;color:#8c1919}}.heatmap .partial{{background:#fff0cc;color:#744800}}.heatmap .pending{{background:#edf2f6;color:#182637}}.scroll:focus-visible{{outline:3px solid #1d4ed8}}</style><div class="scroll heatmap" tabindex="0" role="region" aria-label="Screen quality matrix"><table><caption>Screen by audit category</caption><thead><tr><th scope="col">Screen</th>{headers}</tr></thead><tbody>{rows}</tbody></table></div><h2>Release trend</h2><div class="scroll" tabindex="0" role="region" aria-label="Release trend"><table><caption>Saved assessments; changes shown only for comparable scopes</caption><thead><tr><th scope="col">Build</th><th scope="col">Score</th><th scope="col">Coverage</th><th scope="col">Verdict</th><th scope="col">Score change</th></tr></thead><tbody>{history}</tbody></table></div></section>'''
