import json
import unittest
from unittest.mock import patch
from publish_comparisons import saved_tables, public_tables, comparison

class Tests(unittest.TestCase):
    def test_archive(self):
        self.assertEqual([p for p,_ in saved_tables() if p.parent.name=='inkling-648'],[])

    def test_mirror(self):
        data=comparison(b'{"results":{"v72":{"schema":{"correct":1,"total":2},"identity":{"private":"ignored"}}}}')
        self.assertFalse(b'private' in data)
        item=dict(id='aag1091/netconfig-new',tags=['netconfig-stable'],sha='abc',
                  siblings=[dict(rfilename='results/v72/comparison.csv')])
        with patch('publish_comparisons.download',side_effect=[json.dumps([item]),data]):
            (p,csv),=public_tables()
            self.assertEqual(csv,data)
            self.assertEqual(p.as_posix(),'results/netconfig-new--v72/comparison.csv')

    def test_invalid(self):
        with self.assertRaises(ValueError):
            comparison(b'{"results":{"v1":{"schema":{"correct":3,"total":2}}}}')

if __name__=='__main__':
    unittest.main()
