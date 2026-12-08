"""Build the public aggregate technical report and render every PDF page locally."""
from pathlib import Path
from xml.sax.saxutils import escape
import re,json
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether


def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--phase10',action='store_true');args=parser.parse_args()
    source=Path('docs/PHASE_10_TECHNICAL_REPORT.md' if args.phase10 else 'docs/TECHNICAL_REPORT.md');target=Path('output/pdf/technical_report_phase10.pdf' if args.phase10 else 'output/pdf/technical_report.pdf')
    target.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='BodyReport',fontName='Helvetica',fontSize=9.2,leading=12.5 if args.phase10 else 13,spaceAfter=6 if args.phase10 else 7))
    styles['Title'].fontName='Helvetica-Bold';styles['Title'].textColor=colors.HexColor('#123F3A')
    styles['Heading1'].fontSize=15;styles['Heading1'].leading=19;styles['Heading1'].spaceBefore=14
    styles['Heading2'].fontSize=11;styles['Heading2'].spaceBefore=9
    small=ParagraphStyle('TableReport',parent=styles['BodyReport'],fontSize=7.5,leading=10,spaceAfter=0)
    def p(text,style='BodyReport'):
        text=escape(text);text=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',text);text=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',text)
        return Paragraph(text,styles[style])
    flow=[];lines=source.read_text(encoding='utf-8').replace('—','-').replace('–','-').splitlines();i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[:\- ]+',c) for c in cells):rows.append([Paragraph(escape(c),small) for c in cells])
                i+=1
            if rows:
                width=A4[0]-88;columns=len(rows[0]);widths=[width/columns]*columns
                if columns==7:widths=[width*v for v in ((.22,.14,.14,.10,.18,.09,.13) if args.phase10 else (.25,.13,.10,.11,.10,.08,.23))]
                elif columns>=5:widths=[width*.28]+[width*.72/(columns-1)]*(columns-1)
                t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
                t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E5F0EC')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#79988F')),('BOTTOMPADDING',(0,0),(-1,-1),5 if args.phase10 else 6),('TOPPADDING',(0,0),(-1,-1),5 if args.phase10 else 6),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F6F8F7')])]))
                flow.extend([t,Spacer(1,9)]) if args.phase10 and len(rows)>12 else flow.append(KeepTogether([t,Spacer(1,9)]))
            continue
        if line.startswith('# '):flow.extend([p(line[2:],'Title'),Spacer(1,8)])
        elif line.startswith('## '):flow.append(p(line[3:],'Heading1'))
        elif line.startswith('### '):flow.append(p(line[4:],'Heading2'))
        elif line.startswith('- '):flow.append(p('• '+line[2:]))
        else:
            text=line
            while i+1<len(lines) and lines[i+1].strip() and not lines[i+1].lstrip().startswith(('#','|','- ')):
                i+=1;text+=' '+lines[i].strip()
            flow.append(p(text))
        i+=1
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#D4DFDA'));canvas.line(44,39,A4[0]-44,39)
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#45645B'))
        canvas.drawString(44,27,'FatakPay assignment | Exploratory prototype | Public aggregates only')
        canvas.drawRightString(A4[0]-44,27,str(doc.page))
    SimpleDocTemplate(str(target),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=44,bottomMargin=53,
                      title='Loan Collection Conversation Analysis - Technical Report',author='Assignment implementation').build(flow,onFirstPage=footer,onLaterPages=footer)
    import pymupdf
    render=Path('results/private/report_render_phase10' if args.phase10 else 'results/private/report_render');render.mkdir(parents=True,exist_ok=True)
    pdf=pymupdf.open(target);checks=[]
    for i,page in enumerate(pdf):
        page.get_pixmap(matrix=pymupdf.Matrix(1.3,1.3)).save(render/f'page-{i+1}.png')
        blocks=page.get_text('blocks');checks.append({'page':i+1,'characters':len(page.get_text()),'blocks_outside_page':sum(b[0]<0 or b[1]<0 or b[2]>page.rect.width+.5 or b[3]>page.rect.height+.5 for b in blocks)})
    Path('results/private/report_verification_phase10.json' if args.phase10 else 'results/private/report_verification.json').write_text(json.dumps({'pages':len(pdf),'checks':checks},indent=2))
    print(json.dumps({'pdf':str(target),'pages':len(pdf),'all_pages_rendered':True,'outside_page_blocks':sum(c['blocks_outside_page'] for c in checks)}))


if __name__=='__main__':main()
