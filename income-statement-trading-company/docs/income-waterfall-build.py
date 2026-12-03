import json, copy
import vl_convert as vlc
D = '/tmp/claude-0/-home-claude/dd8ce27b-30f9-5f57-b02f-bcbc890598ac/scratchpad/wf/'

raw = [
 ("Revenue",1,24291462.86,20654066.46,3637396.40,0.17611,"-134620,249751,562347,378456,368249,603172,404259,252189,35042,296124,426665,195762"),
 ("Cost of Goods Sold",3,-18077405.50,-14970171.82,-3107233.68,-0.20756,"448967,-245140,-601678,-293655,-415627,-403217,-373918,-255790,-212597,-124074,-455629,-174876"),
 ("Gross Profits",5,6214057.36,5683894.64,530162.72,0.09327,"314347,4611,-39331,84801,-47378,199956,30342,-3601,-177555,172050,-28964,20887"),
 ("Operating Expenses",7,-5586558.82,-5254515.83,-332042.99,-0.06319,"-260874,-7459,51846,-80885,32652,-159643,-51541,-10353,157077,-107295,34547,69884"),
 ("EBITDA",9,627498.54,429378.81,198119.73,0.46141,"53473,-2848,12516,3916,-14726,40313,-21199,-13955,-20478,64755,5583,90770"),
 ("Depreciation & Ammortization",10,-287064.73,-284684.54,-2380.19,-0.00836,"1102,1102,1102,601,1102,-9940,23144,23144,28865,-57314,1102,-16390"),
 ("Profit Before Interest and Tax",12,340433.81,144694.27,195739.54,1.35278,"54575,-1746,13618,4517,-13624,30373,1945,9189,8387,7441,6685,74380"),
 ("Interest",13,-166080.31,-91096.30,-74984.01,-0.82313,"800,514,-240,-4769,-7272,-8729,-9007,-9437,-9002,-7412,-7748,-12680"),
 ("Profit Before Tax",15,174353.51,53597.97,120755.54,2.25299,"55375,-1232,13378,-252,-20896,21644,-7062,-248,-615,29,-1063,61700"),
 ("Tax",16,-39395.53,-10183.58,-29211.95,-2.86853,"-10521,234,-2542,12,3905,-5185,1317,-67,99,-1187,174,-15451"),
 ("Profit After Tax",18,134957.98,43414.39,91543.59,2.10860,"44854,-998,10836,-240,-16990,16459,-5745,-316,-516,-1158,-889,46248"),
]
MN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
def values(view):
    out=[]
    for g,c,a,b,v,p,mv in raw:
        mvs=[int(x) for x in mv.split(',')]
        for i,m in enumerate(mvs):
            if view=='Annual':
                out.append(dict(Group=g,CategoryID=c,Month=MN[i],Period=i+1,WF_View='Annual',WF_Actual=a,WF_Budget=b,WF_Variance=v,WF_Variance_pct=p))
            else:
                if g.startswith('Depreciation') and i in (6,7,8):
                    out.append(dict(Group=g,CategoryID=c,Month=MN[i],Period=i+1,WF_View='12 months',WF_Actual=None,WF_Budget=-23144.0,WF_Variance=23144.0,WF_Variance_pct=None)); continue
                out.append(dict(Group=g,CategoryID=c,Month=MN[i],Period=i+1,WF_View='12 months',WF_Actual=a/12,WF_Budget=a/12-m,WF_Variance=m,WF_Variance_pct=(m/abs(a/12-m)) if a/12-m else None))
    return out

SUBS = ["Gross Profits","EBITDA","Profit Before Interest and Tax","Profit Before Tax","Profit After Tax"]
COSTS = ["Cost of Goods Sold","Operating Expenses","Depreciation & Ammortization","Interest","Tax"]
fmt = lambda f: ("abs(%s) >= 1000000 ? format(%s / 1000000, '.2f') + 'M' : format(%s / 1000, '.0f') + 'k'" % (f,f,f))
sfmt = lambda f: ("(%s >= 0 ? '+' : '−') + (abs(%s) >= 1000000 ? format(abs(%s) / 1000000, '.2f') + 'M' : format(abs(%s) / 1000, '.0f') + 'k')" % (f,f,f,f))
def mfmt(f):
    a = "abs(%s)" % f
    return "(%s >= 0 ? '+' : '−') + (%s >= 1000000 ? format(%s / 1000000, '.2f') + 'M' : %s >= 10000 ? format(%s / 1000, '.0f') + 'k' : %s >= 1000 ? format(%s / 1000, '.1f') + 'k' : format(%s, '.0f'))" % (f,a,a,a,a,a,a,a)
mid = {"scale": "y", "field": "Group", "offset": {"signal": "bandwidth('y') / 2"}}
rowfont = {"signal": "datum.isSub ? 21 : 18"}
bold = {"signal": "datum.isSub ? 'bold' : 'normal'"}
def hdr(x, text, src=None, align="center"):
    m = {"type": "text", "encode": {"update": {"x": x, "y": {"signal": "headH - 14"}, "align": {"value": align},
         "text": text, "fill": {"signal": "textMuted"}, "fontSize": {"value": 16}, "fontWeight": {"value": "bold"}}}}
    if src: m["from"] = {"data": src}
    return m

spec = {
 "$schema": "https://vega.github.io/schema/vega/v6.json",
 "description": "Income statement variance, group level. Annual view: Actual, Budget, running variance waterfall and variance % lollipop. 12 months view: one feint red/green bar per month, coloured by variance to budget. Green = favourable, red = adverse.",
 "background": "transparent",
 "autosize": {"type": "fit", "contains": "padding"},
 "padding": {"left": 10, "right": 16, "top": 8, "bottom": 8},
 "signals": [
  {"name": "good", "value": "#16A34A"}, {"name": "bad", "value": "#DC2626"},
  {"name": "goodText", "value": "#86EFAC"}, {"name": "badText", "value": "#FF8F8F"},
  {"name": "textMain", "value": "#F0F0F0"}, {"name": "textMuted", "value": "#B8B8B8"},
  {"name": "headH", "value": 44},
  {"name": "actX", "value": 440}, {"name": "budX", "value": 560},
  {"name": "wfX0", "update": "600"},
  {"name": "wfX1", "update": "max(wfX0 + 260, width * 0.62)"},
  {"name": "pctX0", "update": "wfX1 + 70"},
  {"name": "pctX1", "update": "width - 30"},
  {"name": "mX0", "update": "350"}, {"name": "heatCap", "value": 0.30},
  {"name": "mX1", "update": "width - 10"},
  {"name": "subs", "value": SUBS}, {"name": "costs", "value": COSTS}
 ],
 "data": [
  {"name": "dataset"},
  # one row per group, always (drives the row scale)
  {"name": "groups", "source": "dataset", "transform": [
    {"type": "aggregate", "groupby": ["Group", "CategoryID"]},
    {"type": "collect", "sort": {"field": "CategoryID"}},
    {"type": "formula", "expr": "indexof(subs, datum.Group) >= 0", "as": "isSub"}
  ]},
  # which view is selected (one row)
  {"name": "viewA", "source": "dataset", "transform": [
    {"type": "aggregate", "groupby": ["WF_View"]}, {"type": "filter", "expr": "datum.WF_View == 'Annual'"}]},
  {"name": "viewM", "source": "dataset", "transform": [
    {"type": "aggregate", "groupby": ["WF_View"]}, {"type": "filter", "expr": "datum.WF_View == '12 months'"}]},
  # month headers
  {"name": "months", "source": "viewM"},
  # ---------- annual view ----------
  {"name": "rows", "source": "dataset", "transform": [
    {"type": "filter", "expr": "datum.WF_View == 'Annual'"},
    {"type": "aggregate", "groupby": ["Group", "CategoryID"],
     "fields": ["WF_Actual", "WF_Budget", "WF_Variance", "WF_Variance_pct"], "ops": ["max", "max", "max", "max"],
     "as": ["a", "b", "v", "p"]},
    {"type": "collect", "sort": {"field": "CategoryID"}},
    {"type": "formula", "expr": "indexof(subs, datum.Group) >= 0", "as": "isSub"},
    {"type": "formula", "expr": "indexof(costs, datum.Group) >= 0 ? -1 : 1", "as": "mult"},
    {"type": "formula", "expr": "datum.a * datum.mult", "as": "act"},
    {"type": "formula", "expr": "datum.b * datum.mult", "as": "bud"},
    {"type": "formula", "expr": "datum.v", "as": "var"},
    {"type": "formula", "expr": "datum.isSub ? 0 : datum.var", "as": "step"},
    {"type": "window", "ops": ["sum"], "fields": ["step"], "as": ["cum"], "frame": [None, 0]},
    {"type": "formula", "expr": "datum.isSub ? 0 : datum.cum - datum.step", "as": "start"},
    {"type": "formula", "expr": "datum.isSub ? datum.var : datum.cum", "as": "end"},
    {"type": "formula", "expr": "isValid(datum.p) ? max(-1, min(1, datum.p)) : null", "as": "pctC"}
  ]},
  # ---------- 12 month view ----------
  {"name": "cells", "source": "dataset", "transform": [
    {"type": "filter", "expr": "datum.WF_View == '12 months' && (isValid(datum.WF_Actual) || isValid(datum.WF_Budget))"},
    {"type": "formula", "expr": "indexof(subs, datum.Group) >= 0", "as": "isSub"},
    {"type": "formula", "expr": "indexof(costs, datum.Group) >= 0 ? -1 : 1", "as": "mult"},
    {"type": "formula", "expr": "isValid(datum.WF_Actual) ? datum.WF_Actual * datum.mult : 0", "as": "act"},
    {"type": "formula", "expr": "datum.act < 0 ? '(' + format(abs(datum.act), ',.0f') + ')' : format(datum.act, ',.0f')", "as": "txt"},
    {"type": "formula", "expr": "isValid(datum.WF_Variance) ? datum.WF_Variance : (isValid(datum.WF_Budget) ? -datum.WF_Budget : 0)", "as": "varC"},
    {"type": "formula", "expr": "(isValid(datum.WF_Budget) && datum.WF_Budget != 0) ? datum.varC / abs(datum.WF_Budget) : null", "as": "pctV"},
    {"type": "formula", "expr": "isValid(datum.pctV) ? min(1, abs(datum.pctV) / heatCap) : 0", "as": "heat"},
    {"type": "formula", "expr": "isValid(datum.pctV) ? 0.14 + 0.66 * datum.heat : 0", "as": "op"}
  ]}
 ],
 "scales": [
  {"name": "y", "type": "band", "domain": {"data": "groups", "field": "Group"},
   "range": [{"signal": "headH"}, {"signal": "height"}], "paddingInner": 0.0},
  {"name": "xw", "type": "linear",
   "domain": {"fields": [{"data": "rows", "field": "start"}, {"data": "rows", "field": "end"}]},
   "zero": True, "nice": True, "range": [{"signal": "wfX0 + 60"}, {"signal": "wfX1 - 60"}]},
  {"name": "xp", "type": "linear", "domain": [-1, 1], "range": [{"signal": "pctX0 + 70"}, {"signal": "pctX1 - 120"}]},
  {"name": "xm", "type": "band", "domain": [1,2,3,4,5,6,7,8,9,10,11,12],
   "range": [{"signal": "mX0"}, {"signal": "mX1"}], "paddingInner": 0.0}
 ],
 "marks": [
  # separators above subtotal rows
  {"type": "rule", "from": {"data": "groups"}, "encode": {"update": {
     "x": {"value": 0}, "x2": {"signal": "width"}, "y": {"scale": "y", "field": "Group"},
     "stroke": {"value": "#555555"}, "strokeWidth": {"signal": "datum.isSub ? 1 : 0"}}}},
  # row labels (both views)
  {"type": "text", "from": {"data": "groups"}, "encode": {"update": {
     "x": {"value": 4}, "y": mid["offset"] and {"scale": "y", "field": "Group", "offset": {"signal": "bandwidth('y') / 2"}},
     "baseline": {"value": "middle"}, "text": {"field": "Group"}, "fill": {"signal": "textMain"},
     "fontSize": rowfont, "fontWeight": bold}}},

  # ================= ANNUAL VIEW =================
  hdr({"signal": "actX"}, {"value": "Actual"}, "viewA", "right"),
  hdr({"signal": "budX"}, {"value": "Budget"}, "viewA", "right"),
  hdr({"signal": "(wfX0 + wfX1) / 2"}, {"value": "Δ Budget"}, "viewA"),
  hdr({"signal": "(pctX0 + pctX1) / 2"}, {"value": "Δ % Budget"}, "viewA"),
  {"type": "text", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "actX"}, "y": mid, "baseline": {"value": "middle"}, "align": {"value": "right"},
     "fill": {"signal": "textMain"}, "fontSize": rowfont, "fontWeight": bold, "text": {"signal": fmt("datum.act")}}}},
  {"type": "text", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "budX"}, "y": mid, "baseline": {"value": "middle"}, "align": {"value": "right"},
     "fill": {"signal": "textMuted"}, "fontSize": rowfont, "fontWeight": bold, "text": {"signal": fmt("datum.bud")}}}},
  {"type": "rule", "from": {"data": "viewA"}, "encode": {"update": {"x": {"signal": "scale('xw', 0)"}, "x2": {"signal": "scale('xw', 0)"},
     "y": {"signal": "headH"}, "y2": {"signal": "height"}, "stroke": {"value": "#8A8A8A"}, "strokeWidth": {"value": 1.4}}}},
  {"type": "rect", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "scale('xw', min(datum.start, datum.end))"}, "x2": {"signal": "scale('xw', max(datum.start, datum.end))"},
     "y": {"scale": "y", "field": "Group", "offset": {"signal": "bandwidth('y') * 0.20"}},
     "height": {"signal": "bandwidth('y') * 0.60"},
     "fill": {"signal": "datum.var >= 0 ? good : bad"},
     "tooltip": {"signal": "{'Group': datum.Group, 'Actual': format(datum.act, ',.0f'), 'Budget': format(datum.bud, ',.0f'), 'Variance': format(datum.var, ',.0f')}"}}}},
  {"type": "text", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "scale('xw', max(datum.start, datum.end)) + 6"}, "y": mid, "baseline": {"value": "middle"}, "align": {"value": "left"},
     "fill": {"signal": "datum.var >= 0 ? good : bad"}, "fontSize": {"signal": "datum.isSub ? 16 : 14"},
     "text": {"signal": "datum.var >= 0 ? '▲' : '▼'"}}}},
  {"type": "text", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "scale('xw', max(datum.start, datum.end)) + 22"}, "y": mid, "baseline": {"value": "middle"}, "align": {"value": "left"},
     "fill": {"signal": "textMain"}, "fontSize": {"signal": "datum.isSub ? 19 : 17"}, "fontWeight": bold,
     "text": {"signal": sfmt("datum.var")}}}},
  {"type": "rule", "from": {"data": "viewA"}, "encode": {"update": {"x": {"signal": "scale('xp', 0)"}, "x2": {"signal": "scale('xp', 0)"},
     "y": {"signal": "headH"}, "y2": {"signal": "height"}, "stroke": {"value": "#8A8A8A"}, "strokeWidth": {"value": 1.4}}}},
  {"type": "rule", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "scale('xp', 0)"}, "x2": {"signal": "scale('xp', datum.pctC)"}, "y": mid,
     "stroke": {"signal": "datum.var >= 0 ? good : bad"}, "strokeWidth": {"value": 2.2}}}},
  {"type": "symbol", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "scale('xp', datum.pctC)"}, "y": mid, "shape": {"value": "circle"}, "size": {"value": 90},
     "fill": {"value": "#111111"}, "stroke": {"signal": "datum.var >= 0 ? good : bad"}, "strokeWidth": {"value": 2}}}},
  {"type": "text", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "datum.pctC >= 0 ? scale('xp', datum.pctC) + 12 : scale('xp', datum.pctC) - 12"}, "y": mid,
     "baseline": {"value": "middle"}, "align": {"signal": "datum.pctC >= 0 ? 'left' : 'right'"},
     "fill": {"signal": "datum.var >= 0 ? good : bad"}, "fontSize": {"signal": "datum.isSub ? 16 : 14"},
     "text": {"signal": "datum.var >= 0 ? '▲' : '▼'"}}}},
  {"type": "text", "from": {"data": "rows"}, "encode": {"update": {
     "x": {"signal": "datum.pctC >= 0 ? scale('xp', datum.pctC) + 28 : scale('xp', datum.pctC) - 28"}, "y": mid,
     "baseline": {"value": "middle"}, "align": {"signal": "datum.pctC >= 0 ? 'left' : 'right'"},
     "fill": {"signal": "textMain"}, "fontSize": {"signal": "datum.isSub ? 19 : 17"}, "fontWeight": bold,
     "text": {"signal": "abs(datum.p) > 10 ? 'n/m' : (datum.p >= 0 ? '+' : '−') + format(abs(datum.p) * 100, '.1f') + '%'"}}}},

  # ================= 12 MONTH VIEW (monthly ACTUALS, number coloured by variance to budget) =================
  {"type": "text", "from": {"data": "cells"}, "encode": {"update": {
     "x": {"signal": "scale('xm', datum.Period) + bandwidth('xm') / 2"}, "y": {"scale": "y", "field": "Group", "offset": {"signal": "bandwidth('y') / 2"}},
     "baseline": {"value": "middle"}, "align": {"value": "center"},
     "fill": {"signal": "datum.varC > 0 ? goodText : datum.varC < 0 ? badText : textMain"},
     "fontSize": {"value": 18}, "fontWeight": bold,
     "text": {"field": "txt"},
     "tooltip": {"signal": "{'Group': datum.Group, 'Month': datum.Month, 'Actual': format(datum.act, ',.0f'), 'Budget': format(datum.WF_Budget * datum.mult, ',.0f'), 'Variance': format(datum.varC, ',.0f'), 'Variance %': isValid(datum.pctV) ? format(datum.pctV, '+.1%') : 'n/a'}"}}}}
 ]
}
# month header: one text per month from a 12-row dataset
spec["data"].append({"name": "monthHdr", "source": "dataset", "transform": [
    {"type": "filter", "expr": "datum.WF_View == '12 months'"},
    {"type": "aggregate", "groupby": ["Period"], "fields": ["Month"], "ops": ["min"], "as": ["Month"]}]})
spec["marks"] = [m for m in spec["marks"] if not (m.get("from", {}).get("data") == "months")]
spec["marks"].append({"type": "text", "from": {"data": "monthHdr"}, "encode": {"update": {
    "x": {"signal": "scale('xm', datum.Period) + bandwidth('xm') / 2"}, "y": {"signal": "headH - 14"},
    "align": {"value": "center"}, "text": {"field": "Month"}, "fill": {"signal": "textMuted"},
    "fontSize": {"value": 16}, "fontWeight": {"value": "bold"}}}})
spec["data"] = [d for d in spec["data"] if d["name"] != "months"]

json.dump(spec, open(D + 'income-waterfall-vega-spec.json', 'w'), indent=2)

for view, name in (('Annual', 'annual'), ('12 months', 'months')):
    r = copy.deepcopy(spec)
    r['data'][0]['values'] = values(view)
    r['width'] = 1700; r['height'] = 560
    r['autosize'] = {"type": "none"}
    r['background'] = "#242424"
    png = vlc.vega_to_png(json.dumps(r), scale=1.2)
    open(D + 'income-waterfall-%s.png' % name, 'wb').write(png)
print('ok')
