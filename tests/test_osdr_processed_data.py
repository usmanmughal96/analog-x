import unittest

from scripts.download_osdr_processed_data import ALLOWLIST, MAX_FILE_SIZE


class OSDRDownloadPolicyTests(unittest.TestCase):
    def test_allowlist_is_narrow_and_has_three_study_domains(self):
        self.assertEqual(set(ALLOWLIST), {"OSD-750", "OSD-767", "OSD-1018"})
        names = {name for rows in ALLOWLIST.values() for name in rows}
        self.assertEqual(len(names), 20)
        self.assertTrue(all(name.lower().endswith((".csv", ".xlsx")) for name in names))

    def test_large_raw_sequence_files_are_not_allowlisted(self):
        names = {name for rows in ALLOWLIST.values() for name in rows}
        self.assertFalse(any(name.lower().endswith((".fastq", ".fq", ".bam", ".tar.gz")) for name in names))
        self.assertLessEqual(MAX_FILE_SIZE, 5_000_000)

    def test_count_matrices_are_explicitly_unormalized(self):
        names = ALLOWLIST["OSD-767"]
        self.assertIn("GLDS-709_rna_seq_RSEM_Unnormalized_Counts_GLbulkRNAseq.csv", names)
        self.assertIn("GLDS-709_rna_seq_STAR_Unnormalized_Counts_GLbulkRNAseq.csv", names)


if __name__ == "__main__":
    unittest.main()
