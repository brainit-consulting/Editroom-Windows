import unittest
from agents_ui import propose,describe

class AgentEdits(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(path='private/folder/source.mp4',start=0,end=8,volume=1,audio=True)]

    def test_batch(self):
        result=propose(self.rows,[
            dict(action='trim',clip=1,start=1,end=7),
            dict(action='split',clip=1,at=4),
            dict(action='duplicate',clip=1),
            dict(action='move',clip=3,destination=1),
            dict(action='remove',clip=2),
            dict(action='colour',clip=1,saturation=0),
            dict(action='fades',clip=2,fade_out=.5),
            dict(action='volume',clip=1,volume=.25)])
        self.assertEqual([c['start'] for c in result],[4,1])
        self.assertEqual(result[0]['grade'],{'Saturation':0})
        self.assertEqual(result[1]['fade_out'],.5)
        self.assertEqual(result[0]['volume'],.25)
        self.assertNotIn('private',str(describe(result)))
        self.assertEqual(self.rows[0]['start'],0)

    def test_invalid_batch_preserves_original(self):
        before=describe(self.rows)
        with self.assertRaises(ValueError):
            propose(self.rows,[dict(action='remove',clip=1),dict(action='split',clip=1,at=3)])
        self.assertEqual(before,describe(self.rows))

if __name__=='__main__':unittest.main()
