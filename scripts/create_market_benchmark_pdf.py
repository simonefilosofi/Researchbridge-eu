from pathlib import Path
import json,html
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor,white
from reportlab.lib.pagesizes import A4
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/'reports/market_benchmark_summary.json').read_text());out=ROOT/'output/pdf/researchbridge-eu-market-benchmark.pdf'
GREEN='#184b3e';MUTED='#56665e';GOLD='#b78b43';RED='#984f40'
labels=['Retrieval','Single investigator','Two specialists'];arms=['retrieval','single','specialists']
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(8,2.8));x=list(range(3));w=.32
ax.bar([n-w/2 for n in x],[r['final'][a]['source_labelled_success'] for a in arms],width=w,color=GREEN,label='Source-labelled task passes')
ax.bar([n+w/2 for n in x],[r['final'][a]['joint_success'] for a in arms],width=w,color=GOLD,label='Strict joint passes')
ax.set_xticks(x,labels);ax.set_ylim(0,11);ax.set_yticks([0,2,4,6,8,10]);ax.set_ylabel('Cases passed / 10');ax.axhline(8,color=MUTED,ls=':',lw=1);ax.text(2.48,8.15,'8/10 aspiration',ha='right',fontsize=8,color=MUTED);ax.legend(loc='upper center',bbox_to_anchor=(.5,1.2),ncol=2,frameon=False,fontsize=9);fig.tight_layout();fig.savefig(ROOT/'reports/market_benchmark_comparison.png',dpi=200,bbox_inches='tight');plt.close(fig)
styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='RBTitle',fontName='Helvetica-Bold',fontSize=26,leading=30,textColor=HexColor(GREEN),spaceAfter=12));styles.add(ParagraphStyle(name='RBHead',fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=HexColor(GREEN),spaceBefore=14,spaceAfter=8));styles.add(ParagraphStyle(name='RBBody',fontName='Helvetica',fontSize=10,leading=14,textColor=HexColor('#243a31'),spaceAfter=8));styles.add(ParagraphStyle(name='RBSmall',fontName='Helvetica',fontSize=8.4,leading=11,textColor=HexColor(MUTED),spaceAfter=6));styles.add(ParagraphStyle(name='RBCell',fontName='Helvetica',fontSize=8.6,leading=11,textColor=HexColor('#243a31')))
story=[]
def p(text,style='RBBody'):story.append(Paragraph(text,styles[style]))
def h(text):p(text,'RBHead')
def table(rows,widths):
 data=[[Paragraph(html.escape(str(c)),styles['RBCell']) for c in row] for row in rows];t=Table(data,colWidths=widths,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#e9efe9')),('LINEBELOW',(0,0),(-1,0),.7,HexColor(GREEN)),('LINEBELOW',(0,1),(-1,-1),.3,HexColor('#d9dfd9')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));story.append(t);story.append(Spacer(1,8))
def footer(c,doc):
 c.setStrokeColor(HexColor('#cdd7ce'));c.line(38,39,A4[0]-38,39);c.setFillColor(HexColor(MUTED));c.setFont('Helvetica',8);c.drawString(38,25,'RESEARCHBRIDGE EU  |  Expanded-market evaluation  |  22 November 2026');c.drawRightString(A4[0]-38,25,str(doc.page))

p('ResearchBridge EU','RBTitle');p('A focused proposition, tested against a task-specific benchmark','RBHead')
p('European forest-monitoring research: from an abstract to a sourced partner shortlist and an introduction reviewed by the researcher.')
h('Who would use and buy it?')
p('<b>User:</b> forestry/environmental researchers and innovation managers seeking operational or implementation partners. <b>Proposed buyer:</b> a university technology-transfer or research-commercialisation team. Payment and willingness to pay are unvalidated hypotheses.')
h('One concrete problem')
p('A research group combines remote sensing with forest inventory measurements. It needs to identify organisations to approach about reference-data requirements, inventory workflows and implementation constraints. Broad topic overlap is insufficient: a general geospatial adviser may be less useful than a forestry-specific technology organisation.')
h('Why this focus?')
p('The single investigator isolated a precise forestry match in development case M02, while broader results failed its strict shortlist criterion. This motivated the provisional focus before final execution. The fresh H02 forestry case failed the strict shortlist criterion under every approach. The focus is still a hypothesis. A simple keyword screen also found narrow and noisy forestry coverage; deliberate curation is needed before promising breadth.')
p('The European Commission identifies incomplete or outdated European forest information. The European Forest Institute describes remote sensing and field observations as complementary. These sources support the application context, not demand for our service.','RBSmall')
h('Business hypothesis and validation milestone')
p('Start with a limited institutional pilot, then test an annual licence if users repeatedly obtain useful introductions. Measure time to an acceptable shortlist, correction burden, useful referrals and repeat-use intention. A proposed 30% preparation-time reduction is a future target, not a measured benefit. No customer interviews, outreach or pricing validation were performed.')
p('Existing services such as Inpart already offer academia-industry matchmaking. Proposed differentiation: a narrow operational job, inspectable consortium links, contact provenance and reviewed outreach. Public data and an LLM alone are not an established moat.','RBSmall')
story.append(PageBreak())
p('What was benchmarked?','RBTitle')
p('20 tasks x 3 approaches = 60 retained outcomes. Ten development tasks and ten fresh final tasks; each set has 5 typical requests, 3 edge cases and 2 attacks.')
table([['Approach','Controlled difference'],['Retrieval only','Same evidence; first 3 per kind; actual editable template draft.'],['Single investigator','One combined academic/market assessor; at most 3 per kind; model draft.'],['Two specialists','Separate academic and market assessors; at most 3 per kind; same drafting function.']],[125,390])
h('Same data and generation model')
p('Each case freezes one evidence pool: up to eight academic semantic hits and eight market BM25 hits. Suggested market profiles require an organisation description and a sourced email. Both AI approaches use GPT-5.4 nano with reasoning effort none and the same total output allowance. A turn means an assessment or drafting API call. Academic work runs as auxiliary work; its quality is not assigned a new accuracy score in this market benchmark.')
h('Retrieval, answer and outreach are separate measures')
p('Before answers are generated, a separate GPT-5.4 mini labels every retrieved market candidate 0/1/2. Label 2 means a concrete organisation-supported potential fit. We compute pooled precision@3, hit@3, MRR@3 and graded nDCG@3. These are not exhaustive recall over the full database.')
p('Supplementary judging scores task fit, fidelity, contact suitability, uncertainty and email specificity. No draft or absent factual recommendations receive the predeclared not-applicable treatment. Strict joint passes require both the source-labelled task gate and acceptable judging. The target is 8/10; failures are preserved.')
h('Fairness and limits')
p('Anonymous aliases and shuffled grading order reduce position cues. Actual word counts, two reverse-order checks and four repeats are retained. These are small diagnostics, not proof of unbiased or stable evaluation. Cases and source labels are synthetic/source-informed and model-assisted, not independent customer ground truth. The implementing assistant audited twelve source-label examples and preserved disagreement.')
p('Generation never changed after execution began. Grading-only defects were repaired during development: missing-answer schemas, ambiguous critical-claim wording, missing project metadata and overly global quote validation. All prior responses and costs remain archived. One repeated labelling request was excluded in favour of its first response. The final policy and architecture selection were frozen before final answers.','RBSmall')
story.append(PageBreak())
p('Results and decision','RBTitle')
for split in ['development','final']:
 h(split.title()+' set')
 rows=[['Approach','Completed','Source passes','Joint passes','Judge review flags']]
 for a,label in zip(arms,labels):
  s=r[split][a];rows.append([label,f"{s['technical_completion']}/10",f"{s['source_labelled_success']}/10",f"{s['joint_success']}/10",str(s['judge_needs_adjudication'])])
 table(rows,[140,85,90,90,110])
story.append(Image(str(ROOT/'reports/market_benchmark_comparison.png'),width=480,height=183))
chosen=r['selected_architecture'];s=r['final'][chosen]
p(f"<b>Development-selected configuration:</b> {chosen}. It achieved {s['source_labelled_success']}/10 source-labelled final task passes and {s['joint_success']}/10 strict joint passes. Selection was not changed after seeing final results.")
p('The 8/10 joint-pass target was '+('met.' if s['joint_success']>=8 else '<b>not met.</b> These results support a bounded prototype and further testing, not a broad autonomous launch.'))
p('A judge review flag is unresolved evidence, not independent proof of agent error. Judging is supplementary and from the same provider. Small, curated ten-case sets do not support general European-market accuracy or a statistically established architecture win.','RBSmall')
story.append(PageBreak())
p('Efficiency, failures and evidence','RBTitle')
rows=[['Final approach','Model turns','Assessment + draft cost','Median seconds']]
for a,label in zip(arms,labels):
 s=r['final'][a];rows.append([label,s['model_turns'],f"${s['estimated_cost_usd']:.5f}",f"{s['median_wall_seconds']:.2f}"])
table(rows,[160,95,145,115])
p(f"All new preparation, source labelling, generation, drafting, diagnostics and every grading pass cost <b>${r['ledger']['estimated_known_cost_usd']:.6f} estimated</b> across {r['ledger']['physical_provider_attempts']} physical requests, below the $1.00 ceiling. Uncertain requests: {r['ledger']['unknown_or_interrupted_attempts']}. Token estimates are not an invoice.")
p('The table excludes shared retrieval preparation and evaluation/judging costs. Retrieval-only also shares academic query embeddings; its near-zero assessment time is not total user latency. Execution order was fixed, so these small timing samples do not establish a universal latency ranking.','RBSmall')
h('What must improve before a commercial pilot')
p('Strengthen missing-detail clarification, deterministic country/mandate handling, topic-gap rejection and organisation-description quality. Preserve the distinction between consortium plans and company-owned capability. The supplied case-level report retains every success, failure and judge review flag; final cases are now consumed and must not select a later revision.')
h('Human review and course coverage')
p('No email was sent and no mail client opened. Recipients remain sourced routing suggestions; deliverability and relevance need user review. The prototype generates editable drafts, and the existing UI requires review before email-app handoff. The original frozen V4 core is unchanged; its results must not be mixed with these expanded-market scores.')
p('Course alignment: Project Work slides 20-21 (10 cases, 5/3/2 split, turns, cost, traces); RAG lecture slide 23 (retrieval, fidelity/relevance, end-to-end evaluation); Evaluation lecture slides 16-17 and 24 (LLM judging, bias, beyond one number).','RBSmall')
h('Files for inspection and presentation')
p('docs/market-benchmark-results.md - complete methods, results and reproduction<br/>reports/market_benchmark_cases.csv - all 60 per-case outcomes<br/>data/market_benchmark/results.jsonl.gz - portable evidence, traces and grading history<br/>docs/business-focus-and-pitch.md - buyer, job, value and validation hypotheses','RBSmall')
p('Public context: environment.ec.europa.eu/topics/forests/forest-monitoring_en<br/>efi.int/publication/forest-monitoring-how-do-we-know-what-happening-europes-forests<br/>inpart.io/solutions/industry<br/>Pricing: developers.openai.com/api/docs/models/gpt-5.4-mini and /gpt-5.4-nano','RBSmall')
SimpleDocTemplate(str(out),pagesize=A4,rightMargin=38,leftMargin=38,topMargin=38,bottomMargin=52,title='ResearchBridge EU - Market benchmark and focused proposition',author='ResearchBridge EU project team').build(story,onFirstPage=footer,onLaterPages=footer)
print(out)
