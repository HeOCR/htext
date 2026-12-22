"""adult_drive_v1.jsonl -> adult_drive_v1.pdf: A4, 8 prompts a sheet, each with its id and two ruled writing lines."""
import json, html, subprocess, sys, os
P = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else 'adult_drive_v1.jsonl')]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
e = html.escape
NAME = (sys.argv[1] if len(sys.argv) > 1 else 'adult_drive_v1.jsonl')[:-6]
sheets = [P[i:i + 8] for i in range(0, len(P), 8)]
css = '''@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font-family:"Frank Ruhl Libre","David Libre","Noto Serif Hebrew",serif;color:#000}
.sheet{width:210mm;height:297mm;padding:12mm 15mm 10mm;page-break-after:always;display:flex;flex-direction:column}
.head{display:flex;justify-content:space-between;align-items:baseline;font-size:10.5pt;border-bottom:.4mm solid #000;padding-bottom:2mm;margin-bottom:3mm}
.head b{font-size:12pt}.code{font-size:10.5pt}.code span{display:inline-block;width:32mm;border-bottom:.3mm solid #000}
.p{flex:1;display:flex;flex-direction:column;justify-content:flex-start;padding-top:1.5mm;border-bottom:.2mm dashed #999}
.t{font-size:14pt;line-height:1.35;display:flex;justify-content:space-between;gap:4mm}.id{font-family:Menlo,monospace;font-size:8pt;color:#444;direction:ltr;white-space:nowrap;padding-top:1.5mm}
.rule{height:10.5mm;border-bottom:.35mm solid #000}
.foot{font-size:7.5pt;color:#333;padding-top:2mm;display:flex;justify-content:space-between}'''
body = []
for n, S in enumerate(sheets, 1):
    blocks = ''.join(f'<div class="p"><div class="t"><span>{e(p["text"])}</span><span class="id">{e(p["id"])}{" *" if p["kind"] == "latin" else ""}</span></div><div class="rule"></div><div class="rule"></div></div>' for p in S)
    body.append(f'''<div class="sheet"><div class="head"><b>העתיקו כל משפט בכתב ידכם, על השורות שמתחתיו</b><span class="code">קוד כותב: <span></span></span>
<span style="direction:ltr;font-family:Menlo,monospace;font-size:9pt">ad1 v1.1 · {n}/{len(sheets)}</span></div>{blocks}
<div class="foot"><span>מקורות הטקסט: דברי הכנסת וחוקי הכנסת, פרויקט בן־יהודה (נחלת הכלל){"; משפטים המסומנים * מוויקיחדשות העברית ותורמיה, CC BY 2.5" if any(p["kind"] == "latin" for p in S) else ""}; דרך htext של HeOCR</span><span style="direction:ltr">HeOCR · CC0</span></div></div>''')
open(NAME + '.html', 'w').write(f'<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><style>{css}</style><body>{"".join(body)}</body></html>')
out = os.path.abspath(NAME + '.pdf'); prof = os.path.abspath('chrome-prof')
subprocess.run([CHROME, '--headless=new', '--disable-gpu', f'--user-data-dir={prof}', '--no-pdf-header-footer', f'--print-to-pdf={out}', 'file://' + os.path.abspath(NAME + '.html')], capture_output=True, timeout=120)
print(out, os.path.getsize(out), len(sheets), 'sheets')
