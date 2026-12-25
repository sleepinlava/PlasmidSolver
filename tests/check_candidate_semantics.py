from pathlib import Path
import subprocess,tempfile,csv,json,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
def rows(p):return list(csv.DictReader(p.open(),delimiter='\t'))
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 def run(script,args,ok=True):
  p=subprocess.run(['Rscript',str(root/'bin'/script),*map(str,args)],capture_output=True,text=True)
  assert (p.returncode==0)==ok,p.stderr
  return p
 (t/'a.fa').write_text('>p1\n'+'ACGT'*100+'\n>p2\n'+'ACGA'*100+'\n')
 (t/'g.tsv').write_text('seq_name\tplasmid_score\np1\t0.99\n')
 base=['--assembly',t/'a.fa','--genomad-summary',t/'g.tsv','--sample-id','s','--out-fasta',t/'p.fa','--out-predictions',t/'pred.tsv','--out-consensus',t/'calls.tsv']
 run('plasmid_consensus.R',base)
 c=rows(t/'calls.tsv')[0];assert c['consensus_method']=='single_tool' and c['evidence_status']=='single_tool_support'
 (t/'s.platon.tsv').write_text('contig_id\tclassification\np2\tplasmid\n')
 run('plasmid_consensus.R',base+['--extra',t/'s.platon.tsv'])
 c={x['contig_id']:x for x in rows(t/'calls.tsv')};assert c['p1']['conflicting_tools']=='' and 'platon' in c['p1']['unknown_tools'],c;assert c['p2']['plasmid_call']=='not_selected'
 (t/'s.platon.tsv').write_text('contig_id\tclassification\np1\tchromosome\n')
 run('plasmid_consensus.R',base+['--extra',t/'s.platon.tsv']);assert rows(t/'calls.tsv')[0]['evidence_status']=='tool_disagreement'
 (t/'meta.tsv').write_text('sample_id\tgroup\na\tcase\nb\tcontrol\nc\tcontrol\n')
 (t/'ab.tsv').write_text('sample_id\tplasmid_id\tcoverage\na\tp1\t1\nb\tp1\t10\nc\tp1\t0\n')
 args=['--abundance',t/'ab.tsv','--feature-column','plasmid_id','--metadata',t/'meta.tsv','--out-metrics',t/'metrics.tsv','--out-beta',t/'beta.tsv','--out-status',t/'status.json']
 run('diversity.R',args);assert rows(t/'metrics.tsv')[0]['analysis_scope']=='candidate_plasmid_contigs';b=rows(t/'beta.tsv');assert float(b[0]['b'])==0 and b[0]['c']=='NA'
 run('differential_abundance.R',['--abundance',t/'ab.tsv','--feature-column','plasmid_id','--metadata',t/'meta.tsv','--out',t/'diff.tsv'])
 (t/'ab.tsv').write_text('sample_id\tplasmid_id\tcoverage\na\tp1\t1\nb\tp1\t10\n');run('diversity.R',args,False)
 (t/'ab.tsv').write_text('sample_id\tcontig_id\tcoverage\n');run('diversity.R',args,False)
 (t/'ab.tsv').write_text('sample_id\tplasmid_id\tcoverage\n');run('diversity.R',args);assert json.loads((t/'status.json').read_text())['status']=='zero_feature_input'
 for script in ['generate_report.R','plasmid_consensus.R','diversity.R','differential_abundance.R']:
  p=subprocess.run(['Rscript','-e','invisible(parse(commandArgs(TRUE)[1]))',str(root/'bin'/script)],capture_output=True,text=True);assert p.returncode==0,p.stderr
 flow=(root/'subworkflows/cross_sample.nf').read_text()
 for name in ['DIVERSITY','DIFFERENTIAL_ABUNDANCE']:assert name+'(ch_plasmid_merged,' in flow
 print('PASS: single-tool, missing evidence, conflict, subset routing, TSS, zero samples, empty catalogue, missing measurements, strict feature identity, R syntax')
