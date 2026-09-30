"""Small contract checks; fixtures are harness QA, not competition evidence."""
import csv
import tempfile
import unittest
from pathlib import Path
from g4_paired_errors import analyze, REQUIRED


def fixtures():
    rows = []
    for detector in ('A', 'B'):
        for parent, cases in (('p1', ('c1', 'c2', 'c3')), ('p2', ('c4',))):
            for case in cases:
                rows.append(dict(detector=detector, parent_id=parent, case_id=case,
                    evidence='hypothetical', family='current', severity='1',
                    role='development', prefix='4', budget='1/120', policy='decision',
                    label='1', alarm='0' if parent == 'p2' else '1'))
    return rows


class ContractTests(unittest.TestCase):
    def run_rows(self, rows):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'predictions.csv'
            with path.open('w', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=REQUIRED)
                writer.writeheader()
                writer.writerows(rows)
            return analyze(path, 'development')

    def test_unequal_siblings_do_not_reweight_parents(self):
        row = self.run_rows(fixtures())[0]
        self.assertEqual(row['both_wrong'], 1)
        self.assertEqual(row['children'], 4)
        self.assertEqual(row['unique_parents'], 2)
        self.assertEqual(row['parent_mean_both_wrong'], 0.5)

    def test_complementarity_is_not_a_deployable_oracle(self):
        rows = fixtures()
        for row in rows:
            row['alarm'] = '0' if (row['detector'] == 'A') == (row['parent_id'] == 'p1') else '1'
        result = self.run_rows(rows)[0]
        self.assertEqual(result['diagnostic_oracle_error'], 0)
        self.assertEqual(result['parent_mean_left_error'], 0.5)
        self.assertEqual(result['parent_mean_right_error'], 0.5)

    def test_reject_missing_coverage(self):
        with self.assertRaises(ValueError):
            self.run_rows(fixtures()[:-1])

    def test_reject_label_mismatch(self):
        rows = fixtures()
        rows[-1]['label'] = '0'
        with self.assertRaises(ValueError):
            self.run_rows(rows)

    def test_reject_duplicates(self):
        rows = fixtures()
        with self.assertRaises(ValueError):
            self.run_rows(rows + [rows[0].copy()])

    def test_reject_budget_mismatch(self):
        rows = fixtures()
        rows[-1]['budget'] = '6/120'
        with self.assertRaises(ValueError):
            self.run_rows(rows)

    def test_reject_cross_role_parent(self):
        rows = fixtures()
        rows[-1]['role'] = 'locked'
        with self.assertRaises(ValueError):
            self.run_rows(rows)


if __name__ == '__main__':
    unittest.main()
