import unittest
from updates import newest

class ReleaseSelection(unittest.TestCase):
    def test_channels_and_numeric_order(self):
        items = [dict(tag_name=tag, draft=draft, prerelease=preview)
                 for tag,draft,preview in [('v0.5.9',False,False),
                                           ('v0.5.10',False,True),
                                           ('v1.0.0',True,False),
                                           ('nightly',False,True)]]
        self.assertEqual(newest(items,'0.5.8',True),items[1])
        self.assertEqual(newest(items,'0.5.8',False),items[0])
        self.assertIsNone(newest(items,'0.5.10',True))

if __name__ == '__main__':
    unittest.main()
