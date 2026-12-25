"""Decision boundaries, missing evidence, reproducible tier labels and FASTA membership."""
import csv
import itertools
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'bin/plasmid_consensus.R'


class TieredTests(unittest.TestCase):
    def run_calls(self, cases, options=(), invalid=False, subset=False):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/'a.fa').write_text(''.join(f'>{i}\n{"A"*n}\n' for i, n, *_ in cases))
            (p/'g.tsv').write_text('seq_name\tplasmid_score\n' + ''.join(
                f'{i}\t0.8\n' for i, _, k, *_ in cases if 'G' in k))
            (p/'s.plasme.tsv').write_text('contig_id\tclassification\tsource_score\tevidence\n' + ''.join(
                f'{i}\tplasmid\t{sc}\t{ev}\n' for i, _, k, sc, ev in cases if 'M' in k))
            (p/'s.plasx.tsv').write_text('contig\tscore\n' + ''.join(
                f'{i}\t0.6\n' for i, _, k, *_ in cases if 'X' in k))
            (p/'s.platon.tsv').write_text('contig_id\n' + ''.join(
                f'{i}\n' for i, _, k, *_ in cases if 'P' in k))
            extras = ['s.plasme.tsv'] if subset else ['s.plasme.tsv','s.plasx.tsv','s.platon.tsv']
            result = subprocess.run(['Rscript', SCRIPT, '--assembly', 'a.fa',
                '--genomad-summary', 'g.tsv', '--extra', *extras, '--out-fasta', 'out.fa',
                '--out-consensus', 'out.tsv', '--out-predictions', 'pred.tsv', *options],
                cwd=p, capture_output=True, text=True)
            if invalid:
                self.assertEqual(result.returncode, 2)
                self.assertIn('finite number', result.stderr)
                self.assertFalse(any((p/f).exists() for f in ('out.tsv','pred.tsv','out.fa')))
                return
            self.assertEqual(result.returncode, 0, result.stderr)
            with (p/'out.tsv').open() as f:
                rows = {r['contig_id']: r for r in csv.DictReader(f, delimiter='\t')}
            selected = {r['contig_id'] for r in rows.values() if r['plasmid_call']=='plasmid'}
            self.assertEqual(selected, {line[1:] for line in (p/'out.fa').read_text().splitlines()
                                        if line.startswith('>')})
            return rows

    def test_all_vote_patterns_and_empty_evidence(self):
        patterns = [''.join(v) for n in range(5) for v in itertools.combinations('GMXP', n)]
        rows = self.run_calls([(k or 'zero', 800, k, 'nan', 'BLASTn') for k in patterns])
        for k in patterns:
            r = rows[k or 'zero']
            self.assertEqual(r['candidate_tier'], 'A' if len(k)>=3 else
                             'B' if k in ('GM','MX','MP') else 'not_selected')
            self.assertEqual(r['plasmid_call'], r['combined_prediction'])
            self.assertEqual(r['consensus_method'], 'tiered')

    def test_source_score_is_never_imputed_or_rounded_for_tier_c(self):
        cases = [('short',999,'M','0.975','Transformer'), ('long',1000,'M','0.997','Transformer'),
                 ('near',999,'M','0.97499999999','Transformer'), ('below',1000,'M','0.99699999','Transformer'),
                 ('wrong',900,'M','1','BLASTn'), ('unknown',900,'M','1','')]
        cases.extend((f'bad{i}',500,'M',val,'Transformer') for i,val in
                     enumerate(['nan','','Inf','NA','bad','1.01','-1']))
        rows = self.run_calls(cases)
        self.assertEqual({k for k,r in rows.items() if r['candidate_tier']=='C'}, {'short','long'})
        self.assertEqual(rows['near']['plasme_source_score'], '0.97499999999')
        self.assertEqual(rows['long']['tier_c_threshold'], '0.997')
        self.assertEqual(rows['short']['evidence_status'], 'single_tool_support')

    def test_override_and_subset(self):
        cases = [('s',999,'M','0.9','Transformer'),('l',1000,'M','0.99','Transformer')]
        rows = self.run_calls(cases, ['--tier-c-short','0.9','--tier-c-long','0.99'])
        self.assertTrue(all(r['candidate_tier']=='C' for r in rows.values()))
        rows = self.run_calls([('p',999,'M','1','Transformer')], subset=True)
        self.assertEqual(rows['p']['consensus_method'],'majority_vote')
        self.assertEqual(rows['p']['plasmid_call'],'not_selected')

    def test_invalid_cutoffs(self):
        for flag,val in [('--tier-c-short','NaN'),('--tier-c-long','1.01')]:
            self.run_calls([], [flag,val], invalid=True)


if __name__=='__main__':
    unittest.main()
