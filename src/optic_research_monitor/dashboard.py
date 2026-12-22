"""Generate a self-contained browser dashboard from a JSON snapshot."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .models import ResearchItem
from .storage import MAX_SNAPSHOT_BYTES, MAX_SNAPSHOT_ITEMS


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<title>OPTIC · Research Monitor</title>
<style>
:root{color-scheme:dark;--bg:#080b12;--panel:#101621;--panel2:#141d2b;--line:#263447;--text:#edf3fb;--muted:#94a3b8;--accent:#d9e7ff;--cyan:#8adce8;--gold:#e7c58d;--green:#9bd8b0;--shadow:0 18px 60px #0007}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 18% -8%,#1a2c42 0,transparent 42%),var(--bg);color:var(--text);font:15px/1.55 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--cyan);text-decoration:none}a:hover{text-decoration:underline}.shell{max-width:1160px;margin:auto;padding:38px 26px 70px}.topline{display:flex;align-items:center;gap:12px;color:var(--muted);font-size:12px;letter-spacing:.16em;text-transform:uppercase}.sigil{width:30px;height:30px;border:1px solid #64748b;border-radius:50%;display:grid;place-items:center;color:#fff;font-size:17px}.hero{display:flex;justify-content:space-between;align-items:end;gap:24px;margin:30px 0 26px}.eyebrow{color:var(--cyan);font-size:11px;letter-spacing:.18em;text-transform:uppercase;font-weight:700}.hero h1{font-size:clamp(34px,6vw,58px);line-height:1.02;letter-spacing:-.045em;margin:8px 0 12px}.hero p{max-width:620px;color:var(--muted);margin:0}.status{white-space:nowrap;border:1px solid var(--line);background:#101923;padding:9px 13px;border-radius:999px;color:var(--green);font-size:12px}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:24px 0}.stat,.toolbar,.item{background:linear-gradient(145deg,#131d2b,#0e141e);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow)}.stat{padding:17px 19px}.stat small{display:block;color:var(--muted);font-size:11px;letter-spacing:.1em;text-transform:uppercase}.stat strong{display:block;font-size:27px;margin-top:5px;font-weight:650}.toolbar{padding:15px;display:grid;grid-template-columns:minmax(220px,1fr) 190px 170px;gap:10px;margin-bottom:16px}.control{width:100%;background:#090f18;color:var(--text);border:1px solid #34445a;border-radius:10px;padding:11px 12px;font:inherit;outline:none}.control:focus{border-color:var(--cyan);box-shadow:0 0 0 3px #8adce822}.results-head{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:12px;margin:16px 2px}.results{display:grid;gap:12px}.item{padding:20px 21px;box-shadow:none}.itemtop{display:flex;align-items:center;justify-content:space-between;gap:14px}.meta{color:var(--muted);font-size:12px;display:flex;gap:9px;flex-wrap:wrap}.score{border:1px solid #395568;color:var(--cyan);border-radius:999px;padding:4px 9px;font-size:11px;white-space:nowrap}.item h2{font-size:18px;line-height:1.35;margin:11px 0 8px;letter-spacing:-.015em}.summary{color:#bac6d6;margin:0 0 14px;font-size:13px;line-height:1.7}.chips{display:flex;gap:7px;flex-wrap:wrap}.chip{font-size:10px;color:#aebbd0;border:1px solid #334155;border-radius:6px;padding:3px 7px}.itemfoot{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:15px;padding-top:12px;border-top:1px solid #263244;color:var(--muted);font-size:11px}.empty{border:1px dashed #435168;border-radius:16px;padding:38px;text-align:center;color:var(--muted)}.footer{margin-top:35px;padding-top:18px;border-top:1px solid var(--line);color:#718096;font-size:11px;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}.notice{color:var(--gold)}
@media(max-width:720px){.shell{padding:24px 15px 45px}.hero{display:block}.status{display:inline-block;margin-top:17px}.stats{gap:8px}.stat{padding:13px}.stat strong{font-size:22px}.toolbar{grid-template-columns:1fr}.item{padding:16px}.itemtop{align-items:flex-start}.item h2{font-size:16px}}
</style>
</head>
<body>
<main class="shell">
  <div class="topline"><span class="sigil" aria-hidden="true">◌</span><span>OPTIC / Independent research utility</span></div>
  <header class="hero"><div><div class="eyebrow">Research intelligence · snapshot viewer</div><h1>Research Monitor</h1><p>A source-attributed view of recent research signals. This dashboard is a standalone artifact: it does not require GitHub, a server, a model provider, or third-party JavaScript.</p></div><div class="status">● Local snapshot</div></header>
  <section class="stats" aria-label="Snapshot summary"><div class="stat"><small>Records</small><strong id="total">—</strong></div><div class="stat"><small>High relevance</small><strong id="high">—</strong></div><div class="stat"><small>Snapshot date</small><strong id="date" style="font-size:16px">—</strong></div></section>
  <section class="toolbar" aria-label="Research filters"><input id="search" class="control" type="search" placeholder="Search titles, abstracts, authors…" aria-label="Search records"><select id="category" class="control" aria-label="Filter by category"><option value="">All categories</option></select><select id="sort" class="control" aria-label="Sort records"><option value="score">Highest relevance</option><option value="date">Newest first</option><option value="title">Title A–Z</option></select></section>
  <div class="results-head"><span id="count">Loading records…</span><span id="query"></span></div>
  <section id="results" class="results" aria-live="polite"></section>
  <footer class="footer"><span>OPTIC · Research Monitor · Read-only source ingestion</span><span class="notice">Relevance scores are keyword triage, not scientific validation.</span></footer>
</main>
<script id="snapshot-data" type="application/json">__SNAPSHOT__</script>
<script>
(() => {
  const snapshot = JSON.parse(document.getElementById('snapshot-data').textContent);
  const items = Array.isArray(snapshot.items) ? snapshot.items : [];
  const $ = (id) => document.getElementById(id);
  const fmt = (value) => { if(!value) return '—'; const d = new Date(value); return Number.isNaN(d.valueOf()) ? value : d.toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'}); };
  const el = (tag, cls, text) => { const node=document.createElement(tag); if(cls) node.className=cls; if(text!==undefined) node.textContent=text; return node; };
  $('total').textContent = String(items.length);
  $('high').textContent = String(items.filter(x => Number(x.relevance_score)>=50).length);
  $('date').textContent = fmt(snapshot.generated_at);
  $('query').textContent = snapshot.query ? 'Query: '+snapshot.query : '';
  const categories = [...new Set(items.flatMap(x => x.categories || []))].sort();
  for(const category of categories){ const option=document.createElement('option'); option.value=category; option.textContent=category; $('category').append(option); }
  function render(){
    const term=$('search').value.trim().toLocaleLowerCase(); const category=$('category').value; const sort=$('sort').value;
    let visible=items.filter(x => (!category || (x.categories||[]).includes(category)) && (!term || [x.title,x.summary,(x.authors||[]).join(' '),x.id].join(' ').toLocaleLowerCase().includes(term)));
    visible.sort((a,b)=> sort==='date' ? String(b.published).localeCompare(String(a.published)) : sort==='title' ? String(a.title).localeCompare(String(b.title)) : Number(b.relevance_score)-Number(a.relevance_score));
    $('count').textContent = `${visible.length} of ${items.length} records`;
    const root=$('results'); root.replaceChildren();
    if(!visible.length){root.append(el('div','empty','No records match these filters. Try another search or category.'));return;}
    for(const item of visible){
      const card=el('article','item'); const top=el('div','itemtop'); const meta=el('div','meta');
      meta.append(el('span','',item.source||'arXiv'),el('span','',fmt(item.published)),el('span','',item.id));
      top.append(meta,el('span','score',`${Number(item.relevance_score)||0}% relevance`));
      const title=el('h2'); const link=el('a','',item.title||'Untitled research item'); link.href=item.url||'#'; link.target='_blank'; link.rel='noopener noreferrer'; title.append(link);
      const summary=el('p','summary',item.summary||'No abstract supplied.');
      const chips=el('div','chips'); for(const c of (item.categories||[]).slice(0,8)) chips.append(el('span','chip',c));
      if((item.relevance_reasons||[]).length) for(const reason of item.relevance_reasons.slice(0,5)) chips.append(el('span','chip','match · '+reason));
      const foot=el('div','itemfoot'); foot.append(el('span','',`${(item.authors||[]).slice(0,4).join(', ')}${(item.authors||[]).length>4?' et al.':''}`),el('span','',`Updated ${fmt(item.updated)}`));
      card.append(top,title,summary,chips,foot); root.append(card);
    }
  }
  ['search','category','sort'].forEach(id=>$(id).addEventListener(id==='search'?'input':'change',render));
  render();
})();
</script>
</body>
</html>'''


def render_dashboard(snapshot: dict[str, Any], output_path: Path) -> Path:
    """Write a self-contained dashboard after validating every embedded record."""
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("items"), list):
        raise ValueError("dashboard snapshot must contain an items array")
    if len(snapshot["items"]) > MAX_SNAPSHOT_ITEMS:
        raise ValueError(f"dashboard cannot render more than {MAX_SNAPSHOT_ITEMS} records")
    normalized_items = [ResearchItem.from_dict(item).to_dict() for item in snapshot["items"]]
    ids = [item["id"] for item in normalized_items]
    if len(ids) != len(set(ids)):
        raise ValueError("dashboard snapshot contains duplicate record identifiers")
    safe_snapshot = dict(snapshot)
    safe_snapshot["items"] = normalized_items
    safe_snapshot["count"] = len(normalized_items)
    payload = json.dumps(safe_snapshot, ensure_ascii=False, separators=(",", ":"))
    if len(payload.encode("utf-8")) > MAX_SNAPSHOT_BYTES:
        raise ValueError("dashboard snapshot exceeds the 20 MB safety limit")
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    html = HTML_TEMPLATE.replace("__SNAPSHOT__", payload)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output_path.parent,
                                         prefix=f".{output_path.name}.", suffix=".tmp", delete=False) as handle:
            temporary_name = handle.name
            handle.write(html)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, output_path)
    except OSError:
        if temporary_name:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
        raise
    return output_path
